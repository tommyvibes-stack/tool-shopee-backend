import hashlib
import time
import requests
import json
import re
from flask import Flask, request, jsonify
from flask_cors import CORS

app = Flask(__name__)
CORS(app) 

# === THÔNG TIN API CỦA BẠN ===
APP_ID = "17307950127"
APP_SECRET = "GOH5WXXITLVRGT64FMW6HZ25Y2A3SCTB"
# ==============================

@app.route('/convert', methods=['POST'])
def convert_links():
    data = request.json
    text = data.get('text', '')
    
    # Gom các sub_id lại, loại bỏ những ô bị để trống
    sub_ids = [data.get('subId1', ''), data.get('subId2', ''), data.get('subId3', '')]
    sub_ids_valid = [s for s in sub_ids if s]

    print(f"\n--- BẮT ĐẦU XỬ LÝ (OPEN API) ---")

    def replace_link(match):
        original_url = match.group(0)
        print(f"[*] Tìm thấy link: {original_url}")
        
        # 1. Khai báo câu hỏi GraphQL
        sub_ids_str = json.dumps(sub_ids_valid) 
        
        graphql_query = f"""mutation {{
  generateShortLink(input: {{originUrl: "{original_url}", subIds: {sub_ids_str}}}) {{
    shortLink
  }}
}}"""
        
        # 2. Tạo lõi bức thư (Payload Body - bắt buộc chuẩn xác không thừa dấu cách)
        payload_dict = {"query": graphql_query}
        payload_body = json.dumps(payload_dict, separators=(',', ':')) 
        
        # 3. Ký tên bảo mật
        timestamp = str(int(time.time()))
        factor = APP_ID + timestamp + payload_body + APP_SECRET
        signature = hashlib.sha256(factor.encode('utf-8')).hexdigest()

        # 4. Dán chữ ký ra bên ngoài vỏ thư
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"SHA256 Credential={APP_ID}, Timestamp={timestamp}, Signature={signature}"
        }
        
        api_url = "https://open-api.affiliate.shopee.vn/graphql"

        try:
            print(f"[*] Đang gửi yêu cầu lên cổng VIP Shopee...")
            response = requests.post(api_url, data=payload_body, headers=headers)
            print(f"[*] Mã trạng thái: {response.status_code}")
            
            result = response.json()
            if response.status_code == 200 and 'errors' not in result:
                new_link = result.get('data', {}).get('generateShortLink', {}).get('shortLink')
                if new_link:
                    print(f"[*] THÀNH CÔNG! Link mới: {new_link}")
                    return new_link
            
            print(f"[!] Shopee trả về lỗi: {result}")
            return original_url 
        except Exception as e:
            print(f"[X] Lỗi hệ thống: {e}")
            return original_url

    url_regex = r'(https?://(?:[a-zA-Z0-9-]+\.)?(?:shopee\.vn|shp\.ee)[^\s]+)'
    converted_text = re.sub(url_regex, replace_link, text)

    print(f"--- KẾT THÚC XỬ LÝ ---\n")
    return jsonify({'converted_text': converted_text})

if __name__ == '__main__':
    print("🚀 Trạm Python (Bản API VIP) đã chạy tại http://localhost:5000")
    app.run(port=5000, debug=True)