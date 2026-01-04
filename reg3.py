import random
import time
import re
import string
import requests
import logging
import json
from concurrent.futures import ThreadPoolExecutor
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait, Select
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.action_chains import ActionChains
from webdriver_manager.chrome import ChromeDriverManager

# --- CẤU HÌNH ---
# Tắt log rác của Selenium
logging.getLogger('selenium').setLevel(logging.CRITICAL)
logging.getLogger('urllib3').setLevel(logging.CRITICAL)

def get_chrome_options(thread_id):
    """Cấu hình Chrome tối ưu cho Cloud Shell để tránh bị phát hiện"""
    chrome_options = Options()
    
    # --- CẤU HÌNH HEADLESS & LINUX ---
    chrome_options.add_argument("--headless=new") 
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.add_argument("--disable-gpu")
    chrome_options.add_argument("--disable-notifications")
    chrome_options.add_argument("--disable-popup-blocking")
    
    # --- FAKE USER AGENT & FINGERPRINT ---
    # Dùng list UA mới nhất để tăng độ trust
    user_agents = [
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36",
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    ]
    chrome_options.add_argument(f"user-agent={random.choice(user_agents)}")
    
    # Các flag ẩn danh tính automation cực quan trọng
    chrome_options.add_argument("--disable-blink-features=AutomationControlled")
    chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
    chrome_options.add_experimental_option("useAutomationExtension", False)
    
    # Chỉnh kích thước cửa sổ ngẫu nhiên chút xíu
    w = random.randint(360, 400)
    h = random.randint(700, 850)
    chrome_options.add_argument(f"--window-size={w},{h}")
    
    return chrome_options

def human_type(element, text):
    """Giả lập gõ phím như người thật"""
    for char in text:
        element.send_keys(char)
        time.sleep(random.uniform(0.05, 0.2)) # Delay ngẫu nhiên giữa các phím

def generate_random_email(name_str):
    """Tạo email ảo nhìn cho uy tín (dạng outlook/hotmail)"""
    clean_name = re.sub(r'[^a-zA-Z0-9]', '', name_str).lower()
    domains = ["hotmail.com", "outlook.com", "outlook.com.vn"]
    random_str = ''.join(random.choices(string.ascii_lowercase + string.digits, k=5))
    return f"{clean_name}.{random_str}@{random.choice(domains)}"

def get_uid_from_cookie(cookie_string):
    """Trích xuất UID chính xác từ Cookie"""
    if "c_user=" in cookie_string:
        match = re.search(r'c_user=(\d+)', cookie_string)
        if match: return match.group(1)
    return None

def run_registration(args):
    thread_id, num_accounts = args
    
    # Cài driver mỗi luồng (hoặc dùng cache)
    try:
        driver_path = ChromeDriverManager().install()
    except:
        # Fallback nếu lỗi network cài driver
        driver_path = "/usr/bin/chromedriver" 

    for i in range(num_accounts):
        driver = None
        try:
            print(f"\n[Luồng {thread_id}] >>> Bắt đầu acc thứ {i+1}...")
            
            service = Service(executable_path=driver_path)
            options = get_chrome_options(thread_id)
            driver = webdriver.Chrome(service=service, options=options)
            
            # --- BYPASS DETECTION SÂU (QUAN TRỌNG) ---
            driver.execute_cdp_cmd("Page.addScriptToEvaluateOnNewDocument", {
                "source": """
                    Object.defineProperty(navigator, 'webdriver', {get: () => undefined});
                    window.navigator.chrome = { runtime: {} };
                """
            })

            # --- DỮ LIỆU REG ---
            ho_list = ["Nguyễn", "Trần", "Lê", "Phạm", "Huỳnh", "Hoàng", "Phan", "Vũ", "Võ", "Đặng", "Bùi", "Đỗ"]
            ten_list = ["Nam", "Long", "Huy", "Tuấn", "Khoa", "Minh", "Duy", "Sơn", "Phúc", "Trí", "Thành", "Kiên"]
            ho = random.choice(ho_list)
            ten = random.choice(ten_list)
            full_name = f"{ho} {ten}"
            email_reg = generate_random_email(f"{ten}{ho}")
            password_reg = f"{ten}@{random.randint(10000,99999)}"
            
            # --- BƯỚC 1: VÀO TRANG ---
            driver.get("https://m.facebook.com/reg/")
            time.sleep(random.uniform(2, 5))

            # --- BƯỚC 2: ĐIỀN TÊN ---
            try:
                # Chờ load form
                WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.NAME, 'firstname')))
                
                firstname_input = driver.find_element(By.NAME, 'firstname')
                lastname_input = driver.find_element(By.NAME, 'lastname')
                
                human_type(firstname_input, ten)
                human_type(lastname_input, ho)
                
                # Nút Next (nếu là dạng form từng bước)
                try:
                    btn_next = driver.find_element(By.XPATH, "//button[@value='Next' or contains(text(), 'Tiếp')]")
                    btn_next.click()
                    time.sleep(2)
                except:
                    pass # Form dạng list dọc thì không cần next ngay
            except Exception as e:
                print(f"[Luồng {thread_id}] Lỗi điền tên (Check IP/Mạng): {e}")
                driver.quit()
                continue

            # --- BƯỚC 3: NGÀY SINH ---
            try:
                WebDriverWait(driver, 5).until(EC.presence_of_element_located((By.ID, "year")))
                
                # Random Year (1995-2005 cho trust)
                Select(driver.find_element(By.ID, "day")).select_by_value(str(random.randint(1, 28)))
                time.sleep(0.5)
                Select(driver.find_element(By.ID, "month")).select_by_value(str(random.randint(1, 12)))
                time.sleep(0.5)
                Select(driver.find_element(By.ID, "year")).select_by_value(str(random.randint(1995, 2004)))
                
                # Next step
                try:
                    driver.find_element(By.XPATH, "//button[contains(@value,'Next') or contains(text(), 'Tiếp')]").click()
                    time.sleep(2)
                except: pass
            except:
                pass # Có thể FB bỏ qua bước này hoặc layout khác

            # --- BƯỚC 4: EMAIL (Thay vì SĐT) ---
            # Dùng email ảo để tránh bị hỏi SMS
            print(f"[Luồng {thread_id}] Đang điền Email: {email_reg}")
            try:
                WebDriverWait(driver, 5).until(EC.presence_of_element_located((By.NAME, 'reg_email__')))
                email_field = driver.find_element(By.NAME, 'reg_email__')
                email_field.clear()
                human_type(email_field, email_reg)
                
                try:
                    driver.find_element(By.XPATH, "//button[contains(@value,'Next') or contains(text(), 'Tiếp')]").click()
                    time.sleep(2)
                except: pass
            except Exception as e:
                print(f"[Luồng {thread_id}] Lỗi điền Email: {e}")

            # --- BƯỚC 5: GIỚI TÍNH ---
            try:
                sex_val = random.choice(["1", "2"]) # 1: Nữ, 2: Nam
                try:
                    driver.find_element(By.CSS_SELECTOR, f"input[value='{sex_val}']").click()
                except:
                    # Layout nút bấm
                    labels = driver.find_elements(By.TAG_NAME, "label")
                    if len(labels) > 2: labels[int(sex_val)].click()
                
                try:
                    driver.find_element(By.XPATH, "//button[contains(@value,'Next') or contains(text(), 'Tiếp')]").click()
                    time.sleep(2)
                except: pass
            except: pass

            # --- BƯỚC 6: MẬT KHẨU ---
            try:
                WebDriverWait(driver, 5).until(EC.presence_of_element_located((By.NAME, 'reg_passwd__')))
                pass_field = driver.find_element(By.NAME, 'reg_passwd__')
                human_type(pass_field, password_reg)
                
                # BẤM ĐĂNG KÝ (QUAN TRỌNG)
                time.sleep(1)
                submit_btn = driver.find_element(By.NAME, 'submit')
                driver.execute_script("arguments[0].scrollIntoView(true);", submit_btn)
                submit_btn.click()
                print(f"[Luồng {thread_id}] Đã bấm nút ĐĂNG KÝ (Sign Up).")
            except Exception as e:
                print(f"[Luồng {thread_id}] Lỗi bước Mật khẩu/Submit: {e}")

            # --- BƯỚC 7: XỬ LÝ SAU KHI BẤM ---
            # Chờ xem nó ra cái gì: Checkpoint, Nhập Code, hay Save Password
            # Nếu ra "Save Password" hoặc "Nhập Code Email" -> Coi như thành công bước 1 (có Cookie)
            
            is_success = False
            final_uid = "0"
            
            try:
                # Chờ URL thay đổi hoặc xuất hiện element lạ
                WebDriverWait(driver, 20).until(
                    EC.any_of(
                        EC.url_contains("save-device"),
                        EC.url_contains("confirmemail"),
                        EC.url_contains("login/save-device"),
                        EC.presence_of_element_located((By.NAME, 'c')), # Ô nhập code
                        EC.presence_of_element_located((By.XPATH, "//*[contains(text(), 'OK') or contains(text(), 'Lưu')]"))
                    )
                )
                print(f"[Luồng {thread_id}] -> Phát hiện chuyển hướng OK.")
                
                # Lấy Cookie ngay lập tức
                cookies = driver.get_cookies()
                cookie_str = "; ".join([f"{c['name']}={c['value']}" for c in cookies])
                
                # Kiểm tra UID trong cookie
                uid = get_uid_from_cookie(cookie_str)
                
                if uid:
                    final_uid = uid
                    is_success = True
                else:
                    # Cố gắng lấy UID từ source nếu cookie chưa có
                    src = driver.page_source
                    match = re.search(r'"ACCOUNT_ID":"(\d+)"', src)
                    if match:
                        final_uid = match.group(1)
                        is_success = True

            except Exception as e:
                print(f"[Luồng {thread_id}] -> Timeout hoặc Checkpoint ngay lập tức.")

            # --- LƯU KẾT QUẢ ---
            if is_success:
                print(f"[Luồng {thread_id}] ==> SUCCESS! UID: {final_uid}")
                with open('TK.txt', 'a', encoding='utf-8') as f:
                    # Format: Email|Pass|Cookie|UID
                    f.write(f"{email_reg}|{password_reg}|{cookie_str}|{final_uid}\n")
            else:
                # Vẫn lưu cookie để check die sau
                cookies = driver.get_cookies()
                cookie_str = "; ".join([f"{c['name']}={c['value']}" for c in cookies])
                print(f"[Luồng {thread_id}] ==> FAILED (Checkpoint).")

        except Exception as e:
            print(f"[Luồng {thread_id}] Crash luồng: {e}")
        finally:
            if driver:
                driver.quit()

def main():
    print("--- TOOL REG FACEBOOK NO VERIFY 2026 (FIX CLOUD SHELL) ---")
    print("Lưu ý: Chạy trên CloudShell miễn phí IP rất xấu, tỉ lệ Live thấp là bình thường.")
    
    try:
        num_threads = int(input('SỐ LUỒNG (1-3): '))
        total_accounts = int(input('TỔNG SỐ ACC: '))
        
        if num_threads < 1: num_threads = 1
        
        # Chia task
        tasks = []
        acc_per_thread = total_accounts // num_threads
        remain = total_accounts % num_threads
        
        for i in range(num_threads):
            count = acc_per_thread + (1 if i < remain else 0)
            if count > 0:
                tasks.append((i, count))

        with ThreadPoolExecutor(max_workers=num_threads) as executor:
            executor.map(run_registration, tasks)
            
    except ValueError:
        print("Nhập số sai rồi.")

if __name__ == "__main__":
    main()
