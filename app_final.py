import streamlit as st
import google.generativeai as genai

# --- 設定頁面配置 ---
st.set_page_config(
    page_title="PeriOp Mastermind (Gemini 3)",
    page_icon="🏥",
    layout="wide"
)

# --- ⚠️⚠️⚠️ 請填入你的 API Key ⚠️⚠️⚠️ ---
# 你的 Key 已經驗證成功，請直接填入
# 從 Streamlit Cloud 的秘密儲存區讀取 Key
GOOGLE_API_KEY = st.secrets["GOOGLE_API_KEY"] 

# --- 設定並連線 (使用你發現的 Gemini 3 Flash Preview) ---
try:
    genai.configure(api_key=GOOGLE_API_KEY)
    
    # 🚀 使用你找到的最新免費版模型
    model = genai.GenerativeModel('models/gemini-3-flash-preview') 
    
except Exception as e:
    st.error(f"設定錯誤: {e}")

# --- 核心邏輯 (針對 Gemini 3 優化的指令) ---
SYSTEM_PROMPT = """
角色：你是一位台灣資深麻醉專科醫師與手術室管理主任。
任務：執行 'PeriOp Mastermind' 圍術期風險評估。

### ⚠️ 輸出格式嚴格規範 (Strict Formatting):
1. **絕對禁止**使用 HTML 標籤 (如 <font>, <span>, <div>)。
2. 若要標示風險等級，請**務必**僅輸出純文字標籤，格式如下：
   - [Low Risk]
   - [Moderate Risk]
   - [High Risk]
   (程式端會自動將這些標籤轉換為對應的顏色，請勿自行上色)

### 核心運算邏輯:
1. **ASA 校正**：若 BMI ≥ 40，ASA 分級不得低於 Class III。
2. **緊急手術加權**：若為緊急手術，死亡率與併發症風險需加權 1.5 ~ 3.0 倍。
3. **老人評估**：若年齡 > 65，需依據 UCLA Geriatric 模型，將「功能狀態」列為高權重因子。

### 請直接輸出以下 Markdown 區塊：

## 📊 1. 風險綜合評估 (Risk Profile)
* **麻醉風險等級**: [Low Risk] / [Moderate Risk] / [High Risk]
* **心臟併發症風險 (RCRI)**: 分數與等級
* **術後噁心嘔吐 (Apfel)**: 分數與等級

## 📝 2. 臨床計畫建議 (Clinical Plan)
* **建議麻醉方式**: (GA / RA / TIVA)
* **必要監測項目**: (標準監測 + 進階監測建議)
* **預估時間**: 手術麻醉時間預估

## ⚠️ 3. 併發症預測
(列出 3 點)

## 🗣️ 4. 醫病共享決策衛教 (SDM Script)
(給家屬的口語說明，語氣堅定且具支持性，勿使用「保證安全」字眼)
"""

# --- UI 介面 ---
st.title("🏥 PeriOp Mastermind: 智能風險評估系統")
st.caption("Engine: Google Gemini 3 Flash (Next Gen Preview)")
st.markdown("---")

col1, col2 = st.columns([1, 2])

with col1:
    st.header("👤 病患資料")
    with st.container(border=True):
        procedure = st.text_input("手術術式", value="Laparoscopic Cholecystectomy")
        age = st.number_input("年齡", 0, 120, 65)
        is_emergency = st.toggle("🚨 緊急手術", False)
        gender = st.radio("性別", ["男性", "女性"], horizontal=True)
        height = st.number_input("身高 (cm)", value=160)
        weight = st.number_input("體重 (kg)", value=70)
        bmi = weight / ((height/100)**2)
        st.info(f"BMI: {bmi:.1f}")

    st.header("🩺 臨床評估")
    with st.container(border=True):
        asa_class = st.selectbox("ASA 分級", ["Class I", "Class II", "Class III", "Class IV", "Class V"])
        functional = st.selectbox("功能狀態", ["> 10 METs (優秀)", "4-10 METs (中等)", "< 4 METs (差)"])
        
        st.write("**RCRI 心臟風險因子**")
        rcri_list = []
        if st.checkbox("高風險手術"): rcri_list.append("High Risk Surgery")
        if st.checkbox("缺血性心臟病"): rcri_list.append("IHD")
        if st.checkbox("心衰竭"): rcri_list.append("CHF")
        if st.checkbox("腦血管病變"): rcri_list.append("CVD")
        if st.checkbox("胰島素糖尿病"): rcri_list.append("Insulin DM")
        if st.checkbox("肌酸酐 > 2.0"): rcri_list.append("Cr > 2.0")
        rcri_score = len(rcri_list)
        
        st.write("**Apfel PONV 因子**")
        apfel_list = []
        if gender == "女性": apfel_list.append("Female")
        if st.checkbox("非吸菸者", True): apfel_list.append("Non-smoker")
        if st.checkbox("暈車/PONV史", False): apfel_list.append("History")
        if st.checkbox("術後鴉片類藥物", True): apfel_list.append("Opioids")
        apfel_score = len(apfel_list)

    analyze_btn = st.button("✨ 確定 (Confirm & Analyze)")

with col2:
    if analyze_btn:
        with st.spinner('Gemini 3 Flash 正在極速運算中...'):
            user_input = f"""
            {SYSTEM_PROMPT}
            ---
            【病患數據】
            手術：{procedure}, {age}歲, {gender}, BMI {bmi:.1f}
            狀態：ASA {asa_class}, 緊急={is_emergency}, 功能={functional}
            RCRI: {rcri_score}分 ({rcri_list})
            Apfel: {apfel_score}分 ({apfel_list})
            """
            try:
                response = model.generate_content(user_input)
                text = response.text
                
                # --- 關鍵修正：將純文字標籤轉換為 Streamlit 顏色語法 ---
                # 這樣就不會出現醜醜的 HTML 碼，而是漂亮的顏色字
                text = text.replace("[Low Risk]", ":green[**Low Risk**]")
                text = text.replace("[Moderate Risk]", ":orange[**Moderate Risk**]")
                text = text.replace("[High Risk]", ":red[**High Risk**]")
                
                # 雙重保險：如果 AI 還是雞婆寫了 font 標籤，我們把它清掉
                text = text.replace('<font color="green">', ':green[')
                text = text.replace('<font color="orange">', ':orange[')
                text = text.replace('<font color="red">', ':red[')
                text = text.replace('</font>', ']')

                st.markdown(text)
                st.success("✅ 評估完成")
            except Exception as e:
                st.error(f"連線錯誤: {e}")
                st.info("請檢查 API Key 是否正確。")
    else:
        st.info("👈 請在左側輸入資料並按【確定】")