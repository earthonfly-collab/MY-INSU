# ==========================================
# 프로그램 명: 고객 정보 관리 시스템 (v1.3.1.7)
# 업데이트 날짜: 2026-01-08
# 특이사항: 보안 알람 해결 (Secrets 적용)
# ==========================================

import streamlit as st
import requests
from datetime import datetime
import re
import pandas as pd

# [보안 수정] 코드에서 직접 값을 지우고 Streamlit Secrets에서 가져옵니다.
try:
    NOTION_TOKEN = st.secrets["NOTION_TOKEN"]
    DATABASE_ID = st.secrets["DATABASE_ID"]
except:
    st.error("보안 설정(Secrets)이 완료되지 않았습니다. 관리자에게 문의하세요.")
    st.stop()

headers = {
    "Authorization": f"Bearer {NOTION_TOKEN}",
    "Content-Type": "application/json",
    "Notion-Version": "2022-06-28"
}

st.set_page_config(page_title="고객 관리 시스템 v1.3.1.7", page_icon="📝", layout="centered")

if "form_id" not in st.session_state:
    st.session_state.form_id = 0

# --- 유틸리티 함수들 ---
def format_ssn(ssn_string):
    clean_ssn = re.sub(r'[^0-9]', '', ssn_string)
    if len(clean_ssn) > 6:
        return f"{clean_ssn[:6]}-{clean_ssn[6:13]}"
    return clean_ssn

def format_phone(phone_string):
    clean_phone = re.sub(r'[^0-9]', '', phone_string)
    if len(clean_phone) == 11:
        return f"{clean_phone[:3]}-{clean_phone[3:7]}-{clean_phone[7:]}"
    elif len(clean_phone) == 10:
        if clean_phone.startswith('02'):
            return f"{clean_phone[:2]}-{clean_phone[2:6]}-{clean_phone[6:]}"
        else:
            return f"{clean_phone[:3]}-{clean_phone[3:6]}-{clean_phone[6:]}"
    return clean_phone

# --- 통합 검색 함수 ---
def fast_search_customers(query):
    url = f"https://api.notion.com/v1/databases/{DATABASE_ID}/query"
    q_numeric = re.sub(r'[^0-9]', '', query) if query else ""
    is_numeric_search = len(q_numeric) > 0
    
    payload = {
        "page_size": 100,
        "sorts": [{"property": "날짜", "direction": "descending"}]
    }

    if query and not is_numeric_search:
        payload["filter"] = {
            "or": [
                {"property": "이름", "title": {"contains": query}},
                {"property": "CS현황", "rich_text": {"contains": query}},
                {"property": "성별", "select": {"equals": query}},
                {"property": "유입", "select": {"equals": query}},
                {"property": "판매프로세스", "select": {"equals": query}},
                {"property": "현재상황", "select": {"equals": query}}
            ]
        }

    try:
        response = requests.post(url, json=payload, headers=headers)
        if response.status_code == 200:
            results = response.json().get("results", [])
            rows = []
            for page in results:
                p = page.get("properties", {})
                name_list = p.get("이름", {}).get("title", [])
                name = name_list[0].get("plain_text", "-") if name_list else "-"
                phone = p.get("전화번호", {}).get("phone_number", "") or "-"
                ssn = "".join([t.get("plain_text", "") for t in p.get("주민번호", {}).get("rich_text", [])]) or "-"
                process = p.get("판매프로세스", {}).get("select", {}).get("name", "-") if p.get("판매프로세스", {}).get("select") else "-"
                status = p.get("현재상황", {}).get("select", {}).get("name", "-") if p.get("현재상황", {}).get("select") else "-"
                
                if not query:
                    rows.append({"이름": name, "전화번호": phone, "프로세스": process, "상황": status})
                else:
                    if is_numeric_search:
                        clean_phone = re.sub(r'[^0-9]', '', str(phone))
                        clean_ssn = re.sub(r'[^0-9]', '', str(ssn))
                        if q_numeric in clean_phone or q_numeric in clean_ssn:
                            rows.append({"이름": name, "전화번호": phone, "프로세스": process, "상황": status})
                    else:
                        rows.append({"이름": name, "전화번호": phone, "프로세스": process, "상황": status})
            return pd.DataFrame(rows).drop_duplicates()
    except:
        pass
    return pd.DataFrame()

# --- 메인 UI ---
st.title("🚀 고객 정보 관리 시스템")
st.caption("현재 버전: v1.3.1.7 (보안 강화형)")
st.markdown("---")

# 1. 고객 등록 섹션
st.subheader("📝 신규 고객 등록")
fid = st.session_state.form_id

with st.container(border=True):
    r1_col1, r1_col2 = st.columns(2)
    with r1_col1:
        name = st.text_input("👤 고객 성함 *", key=f"n_{fid}")
    with r1_col2:
        raw_ssn = st.text_input("🆔 주민번호 (숫자만)", key=f"s_{fid}", max_chars=13)
        ssn = format_ssn(raw_ssn)

    r2_col1, r2_col2 = st.columns(2)
    with r2_col1:
        raw_phone = st.text_input("📞 전화번호 (숫자만)", key=f"p_{fid}", max_chars=11)
        phone = format_phone(raw_phone)
    with r2_col2:
        gender = st.selectbox("🚻 성별", ["선택안함", "남성", "여성"], key=f"g_{fid}")

    r3_col1, r3_col2 = st.columns(2)
    with r3_col1:
        inflow = st.selectbox("🛣️ 유입 경로", ["인스타그램", "블로그", "유튜브", "지인소개", "기타"], key=f"i_{fid}")
    with r3_col2:
        process = st.selectbox("⚙️ 판매 프로세스", ["가망고객", "부재", "TA", "초회", "AP", "PC", "계약"], key=f"pr_{fid}")

    r4_col1, r4_col2 = st.columns(2)
    with r4_col1:
        status = st.selectbox("📍 현재 상황", ["대기", "진행중", "보류", "종료"], key=f"st_{fid}")
    with r4_col2:
        addr = st.text_input("🏠 주소", key=f"a_{fid}")

    data_link = st.text_input("🔗 고객 자료 (메모)", key=f"d_{fid}")
    cs_note = st.text_area("💬 CS 현황 (상세 내용)", key=f"c_{fid}")

    if st.button("🚀 노션으로 정보 전송", use_container_width=True, type="primary"):
        if not name:
            st.error("고객 성함은 필수 입력 항목입니다.")
        else:
            payload = {
                "parent": { "database_id": DATABASE_ID },
                "properties": {
                    "이름": { "title": [{ "text": { "content": name } }] },
                    "날짜": { "date": { "start": datetime.now().strftime("%Y-%m-%d") } },
                    "유입": { "select": { "name": inflow } },
                    "판매프로세스": { "select": { "name": process } },
                    "현재상황": { "select": { "name": status } },
                    "전화번호": { "phone_number": phone if phone else None },
                    "주민번호": { "rich_text": [{ "text": { "content": ssn } }] },
                    "성별": { "select": { "name": gender } },
                    "주소": { "rich_text": [{ "text": { "content": addr } }] },
                    "고객자료": { "rich_text": [{ "text": { "content": data_link } }] },
                    "CS현황": { "rich_text": [{ "text": { "content": cs_note } }] }
                }
            }
            res = requests.post("https://api.notion.com/v1/pages", headers=headers, json=payload)
            if res.status_code == 200:
                st.success(f"✅ '{name}' 고객 저장 완료!")
                st.balloons()
                st.session_state.form_id += 1 
                st.rerun()

st.markdown("---")

# 2. 통합 검색 섹션
st.subheader("🔍 통합 검색 및 현황")
keyword = st.text_input("검색어를 입력하세요", placeholder="이름, 주민번호, 전화번호 뒷자리 등...")
search_df = fast_search_customers(keyword)

if not search_df.empty:
    st.table(search_df)
else:
    if keyword:
        st.warning(f"'{keyword}'에 대한 검색 결과가 없습니다.")
    else:
        st.info("최근 등록된 고객 목록입니다.")
        st.table(fast_search_customers(""))