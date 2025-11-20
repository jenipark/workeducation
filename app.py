import streamlit as st
from google import genai
from google.genai.errors import APIError
import os
from dotenv import load_dotenv
import json
from datetime import datetime
import random
import re
import time 

# --- Configuration and Initialization ---

# 1. Load environment variables from .env file immediately
load_dotenv()

# 2. Retrieve the API Key
API_KEY = os.getenv("GEMINI_API_KEY")

# 3. Streamlit Page Configuration
st.set_page_config(
    page_title="Worker Safety Education System",
    layout="wide"
)

# 4. Initialize the Gemini Client
client = None
if API_KEY:
    try:
        # Pass the key explicitly to the client initialization
        client = genai.Client(api_key=API_KEY)
    except Exception as e:
        # print(f"Error initializing Gemini client: {e}") # Suppress print for clean Streamlit output
        client = None

# --------------------------------------------------------------------------
# --- CRITICAL FIX: CUSTOM CSS INJECTION FOR BLUE PRIMARY BUTTONS ---
# This block overrides the color of all buttons set to type='primary' and 
# forces their background and border color to a standard blue (#1E90FF).
st.markdown("""
<style>
/* Target all primary buttons (kind="primary") and override the colors */
.stButton button[kind="primary"] {
    background-color: #1E90FF !important; /* Dodger Blue */
    border-color: #1E90FF !important;
    color: white !important; /* Ensure text is white for contrast */
}
</style>
""", unsafe_allow_html=True)
# --------------------------------------------------------------------------

# --- Predefined Topics ---

# Use English keys for internal identification and Gemini prompting
PREDEFINED_TOPICS = [
    'topic_general_safety',
    'topic_fire_chemical',
    'topic_ppe',
    'topic_machine_equipment',
    'topic_electrical_safety',
    'topic_health_first_aid',
    'topic_psychosocial',
]

# --- Streamlit State Initialization ---

if 'logged_in_user' not in st.session_state:
    st.session_state['logged_in_user'] = None
if 'current_view' not in st.session_state:
    st.session_state['current_view'] = 'login'
if 'lang_code' not in st.session_state:
    st.session_state['lang_code'] = 'fil' # Defaulting to Filipino
if 'history' not in st.session_state:
    # Example history structure: [{'name': 'Juan', 'topic': 'General Workplace Safety', 'topic_display': 'Pangkalahatang Kaligtasan sa Trabaho', 'score': 90, 'passed': True, 'date': '2025-01-01 10:00'}]
    st.session_state['history'] = [] 

# --- Translation Dictionary (10 Languages) ---

# ISO 639-1 language codes are used as keys
LANGUAGES = {
    'en': "English",
    'ko': "Korean (한국어)",
    'fil': "Filipino",
    'uz': "O'zbek (Uzbek)",
    'ne': "Nepali (नेपाली)",
    'vi': "Vietnamese (Tiếng Việt)",
    'zh': "Chinese (中文)",
    'ja': "Japanese (日本語)",
    'ru': "Russian (Русский)",
    'hi': "Hindi (हिन्दी)",
}

# The main translation dictionary
TRANSLATIONS = {
    # Key: [en, ko, fil, uz, ne, vi, zh, ja, ru, hi]
    # Title now includes the icon
    'title': ["🛡️ WORKER SAFETY EDUCATION SYSTEM", "🛡️ 근로자 안전 교육 시스템", "🛡️ Sistema ng Edukasyon sa Kaligtasan ng Manggagawa", "🛡️ Ishchi Xavfsizligi Ta'lim Tizimi", "🛡️ श्रमिक सुरक्षा शिक्षा प्रणाली", "🛡️ Hệ thống Giáo dục An toàn Lao động", "🛡️ 工人安全教育系统", "🛡️ 労働者安全教育システム", "🛡️ Система обучения безопасности труда", "🛡️ श्रमिक सुरक्षा शिक्षा प्रणाली"], 
    'subtitle': ["For Foreign Workers in South Korea", "한국 체류 외국인 근로자를 위한", "Para sa mga Dayuhang Manggagawa sa South Korea", "Janubiy Koreyadagi Chet Ellik Ishchilar Uchun", "दक्षिण कोरियामा विदेशी कामदारहरूका लागि", "Dành cho Lao động Nước ngoài tại Hàn Quốc", "为在韩外国工人", "韓国における外国人労働者のための", "Для иностранных работников в Южной Корее", "दक्षिण कोरिया में विदेशी श्रमिकों के लिए"], 
    'language_selection': ["🌎 Language Selection", "🌎 언어 선택", "🌎 Pagpili ng Wika", "🌎 Tilni Tanlash", "🌎 भाषा चयन", "🌎 Chọn Ngôn ngữ", "🌎 语言选择", "🌎 言語選択", "🌎 Выбор языка", "🌎 भाषा चयन"], 
    'select_language_placeholder': ["Select a language...", "언어를 선택하세요...", "Pumili ng wika...", "Tilni tanlang...", "एक भाषा चुनें...", "Chọn một ngôn ngữ...", "选择语言...", "言語を選択...", "Выберите язык...", "एक भाषा का चयन करें..."], 
    'enter_name_prompt': ["Please enter your name to begin.", "시작하려면 이름을 입력하세요.", "Pakipasok ang iyong pangalan upang magsimula.", "Boshlash uchun ismingizni kiriting.", "सुरु गर्नको लागि कृपया आफ्नो नाम प्रविष्ट गर्नुहोस्।", "Vui lòng nhập tên của bạn để bắt đầu.", "请输入你的名字以开始。", "始めるためにあなたの名前を入力してください。", "Пожалуйста, введите ваше имя, чтобы начать.", "शुरू करने के लिए कृपया अपना नाम दर्ज करें।"], 
    'name_placeholder': ["Enter your name...", "이름을 입력하세요...", "Ilagay ang iyong pangalan...", "Ismingizni kiriting...", "आफ्नो नाम प्रविष्ट गर्नुहोस्...", "Nhập tên của bạn...", "输入你的名字...", "あなたの名前を入力...", "Введите ваше имя...", "अपना नाम दर्ज करें..."], 
    'start_training_btn': ["Start Training", "교육 시작", "Simulan ang Pagsasanay", "O'qitishni Boshlash", "तालिम सुरु गर्नुहोस्", "Bắt đầu Đào tạo", "开始训练", "トレーニング開始", "Начать обучение", "प्रशिक्षण शुरू करें"], 
    'invalid_name_error': ["Please enter a valid name.", "유효한 이름을 입력하세요.", "Pakilagay ng wastong pangalan.", "Iltimos, haqiqiy ism kiriting.", "कृपया मान्य नाम प्रविष्ट गर्नुहोस्।", "Vui lòng nhập tên hợp lệ.", "请输入一个有效的名字。", "有効な名前を入力してください。", "Пожалуйста, введите действительное имя.", "कृपया एक वैध नाम दर्ज करें।"], 
    'footer_verify': ["Employee? Verify a certificate.", "근로자? 수료증을 확인하세요.", "Empleyado? I-verify ang sertipiko.", "Xodimmi? Sertifikatni tekshiring.", "कर्मचारी? एक प्रमाणपत्र प्रमाणित गर्नुहोस्।", "Nhân viên? Xác minh chứng chỉ.", "员工? 验证证书。", "従業員? 証明書を確認。", "Работник? Проверьте сертификат.", "कर्मचारी? एक प्रमाण पत्र सत्यापित करें।"], 
    'history_title': ["Training History", "교육 기록", "Kasaysayan ng Pagsasanay", "O'qitish Tarixi", "तालिम इतिहास", "Lịch sử Đào tạo", "培训历史", "トレーニング履歴", "История обучения", "प्रशिक्षण इतिहास"], 
    'no_history': ["No training records found yet.", "아직 교육 기록이 없습니다.", "Wala pang nakitang tala ng pagsasanay.", "Hali o'qitish yozuvlari topilmadi.", "अहिलेसम्म कुनै तालिम अभिलेख फेला परेन।", "Chưa tìm thấy hồ sơ đào tạo nào.", "尚未找到培训记录。", "Пока нет записей об обучении.", "अभी तक कोई प्रशिक्षण रिकॉर्ड नहीं मिला है।"], 
    'passed': ["PASSED", "합격", "NAKAPASA", "O'TDI", "ウッティーン (Passed)", "ĐÃ QUA", "通過", "合格", "ПРОЙДЕНО", "उत्तीर्ण"], 
    'failed': ["FAILED", "불합격", "BUMAGSAK", "YIQILDI", "असफल", "THẤT BẠI", "失败", "不合格", "ПРОВАЛЕНО", "असफल"], 
    'logout_btn': ["Logout", "로그아웃", "Mag-log Out", "Chiqish", "लगआउट", "Đăng xuất", "登出", "ログアウト", "Выйти", "लॉगआउट"], 
    'dashboard_header': ["Training Dashboard", "교육 대시보드", "Dashboard ng Pagsasanay", "O'qitish Boshqaruv Paneli", "तालिम ड्यासबोर्ड", "Bảng điều khiển Đào tạo", "培训仪表板", "トレーニングダッシュボード", "Панель управления обучением", "प्रशिक्षण डैशबोर्ड"], 
    'dashboard_subtext': ["You can start a new safety test or view your history below.", "아래에서 새로운 안전 테스트를 시작하거나 기록을 확인하세요.", "Maaari kang magsimula ng bagong pagsusulit sa kaligtasan o tingnan ang iyong kasaysayan sa ibaba.", "Yangi xavfsizlik testini boshlashingiz yoki tarixingizni ko'rishingiz mumkin.", "तपाईं नयाँ सुरक्षा परीक्षण सुरु गर्न वा आफ्नो इतिहास हेर्न सक्नुहुन्छ।", "Bạn có thể bắt đầu một bài kiểm tra an toàn mới hoặc xem lịch sử của mình bên dưới.", "您可以开始新的安全测试或查看您的历史记录。", "新しい安全テストを開始するか、以下の履歴を確認できます。", "Вы можете начать новый тест безопасности или просмотреть свою историю ниже.", "आप एक नया सुरक्षा परीक्षण शुरू कर सकते हैं या अपना इतिहास नीचे देख सकते हैं।"], 
    'test_maker_title': ["Start Worker Safety Training", "근로자 안전 교육 시작", "Simulan ang Pagsasanay sa Kaligtasan ng Manggagawa", "Ishchi Xavfsizligi O'qitishni Boshlash", "श्रमिक सुरक्षा तालिम सुरु गर्नुहोस्", "Bắt đầu Đào tạo An toàn Lao động", "开始工人安全培训", "労働安全トレーニングを開始", "Начать обучение безопасности труда", "श्रमिक सुरक्षा प्रशिक्षण शुरू करें"], 
    'topic_label': ["Topic:", "주제:", "Paksa:", "Mavzu:", "विषय:", "Chủ đề:", "主题:", "トピック:", "Тема:", "विषय:"], 
    'api_key_warning': ["⚠ GEMINI_API_KEY environment variable is not set. Test generation will not work.", "⚠ GEMINI_API_KEY 환경 변수가 설정되지 않았습니다. 테스트 생성이 작동하지 않습니다.", "⚠ Ang GEMINI_API_KEY environment variable ay hindi nakatakda. Hindi gagana ang pagbuo ng pagsusulit.", "⚠ GEMINI_API_KEY muhiti o'zgaruvchisi o'rnatilmagan. Test yaratish ishlamaydi.", "⚠ GEMINI_API_KEY वातावरण चर सेट गरिएको छैन। परीक्षण उत्पादनले काम गर्ने छैन।", "⚠ Biến môi trường GEMINI_API_KEY chưa được đặt. Việc tạo bài kiểm tra sẽ không hoạt động.", "⚠ GEMINI_API_KEY 环境变量未设置。测试生成将无法工作。", "⚠ GEMINI_API_KEY 環境変数が設定されていません。テスト生成は機能しません。", "⚠ Переменная среды GEMINI_API_KEY не установлена. Генерация тестов не будет работать.", "⚠ GEMINI_API_KEY पर्यावरण चर सेट नहीं है। परीक्षण निर्माण काम नहीं करेगा।"], 
    'test_settings_header': ["🛠️ Test Settings", "🛠️ 테스트 설정", "🛠️ Mga Setting ng Pagsusulit", "🛠️ Test Sozlamalari", "🛠️ परीक्षण सेटिङहरू", "🛠️ Cài đặt Bài kiểm tra", "🛠️ 测试设置", "🛠️ テスト設定", "🛠️ Настройки теста", "🛠️ परीक्षण सेटिंग्स"], 
    'topic_area_label': ["Select Safety Topic:", "안전 주제를 선택하세요:", "Pumili ng Paksa ng Kaligtasan:", "Xavfsizlik Mavzusini Tanlang:", "सुरक्षा विषय चयन गर्नुहोस्:", "Chọn Chủ đề An toàn:", "选择安全主题:", "安全トピックを選択してください:", "Выберите тему безопасности:", "सुरक्षा विषय का चयन करें:"], 
    'num_questions_label': ["Number of Questions to Generate:", "생성할 질문 수:", "Bilang ng Tanong na Bubuo:", "Yaratiladigan Savollar Soni:", "उत्पन्न गर्नुपर्ने प्रश्नहरूको संख्या:", "Số lượng câu hỏi cần tạo:", "要生成的问卷数量:", "生成する質問の数:", "Количество вопросов для генерации:", "परीक्षण प्रश्न उत्पन्न करें"], 
    'generate_btn': ["✨ Generate Test Questions", "✨ 테스트 질문 생성", "✨ Bumuo ng mga Tanong sa Pagsusulit", "✨ Test Savollarini Yaratish", "✨ परीक्षण प्रश्नहरू उत्पन्न गर्नुहोस्", "✨ Tạo Câu hỏi Bài kiểm tra", "✨ 生成测试问题", "✨ テスト問題を作成", "✨ Сгенерировать тестовые вопросы", "✨ परीक्षण प्रश्न उत्पन्न करें"], 
    'no_topic_warning': ["Please select a topic.", "주제를 선택하세요.", "Pakiusap, pumili ng paksa.", "Iltimos, mavzu tanlang.", "कृपया एउटा विषय चयन गर्नुहोस्।", "Vui lòng chọn một chủ đề.", "请选择主题。", "トピックを選択してください。", "Пожалуйста, выберите тему.", "कृपया एक विषय का चयन करें।"], 
    'api_client_error': ["API client is not initialized. Check your API key.", "API 클라이언트가 초기화되지 않았습니다. API 키를 확인하세요.", "Hindi na-initialize ang API client. Suriin ang iyong API key.", "API klienti ishga tushirilmadi. API kalitingizni tekshiring.", "API क्लाइन्ट सुरु गरिएको छैन। आफ्नो API कुञची जाँच गर्नुहोस्।", "Máy khách API chưa được khởi tạo. Hãy kiểm tra khóa API của bạn.", "API 客户端未初始化。检查你的 API 密钥。", "APIクライアントが初期化されていません。APIキーを確認してください。", "Клиент API не инициализирован. Проверьте ваш ключ API.", "API क्लाइन्ट शुरू नहीं हुआ है। अपनी API कुंजी जांचें।"], 
    'generating_msg': ["Generating {num} safety test questions for {topic}...", "{topic}에 대한 {num}개의 안전 테스트 질문 생성 중...", "{num} tanong sa pagsusulit sa kaligtasan ang ginagawa para sa {topic}...", "{topic} uchun {num} ta xavfsizlik test savoli yaratilmoqda...", "{topic} को लागि {num} सुरक्षा परीक्षण प्रश्नहरू उत्पन्न गर्दै...", "Đang tạo {num} câu hỏi kiểm tra an toàn cho {topic}...", "正在为 {topic} 生成 {num} 个安全测试问题...", "{topic}の安全テスト問題を{num}件生成中...", "Генерируются {num} вопросов теста безопасности для {topic}...", "{topic} के लिए {num} सुरक्षा परीक्षण प्रश्न उत्पन्न किए जा रहे हैं..."], 
    'back_to_dashboard_btn': ["⬅️ Back to Dashboard", "⬅️ 대시보드로 돌아가기", "⬅️ Balik sa Dashboard", "⬅️ Boshqaruv Paneliga Qaytish", "⬅️ ड्यासबोर्ïðð", "⬅️ Quay lại Bảng điều khiển", "⬅️ 返回仪表板", "⬅️ ダッシュボードに戻る", "⬅️ Вернуться к панели управления", "⬅️ डैशबोर्ड पर वापस जाएं"], 
    'take_test_title': ["Take Safety Test", "안전 테스트 응시", "Kumuha ng Pagsusulit sa Kaligtasan", "Xavfsizlik Testini Topsirish", "सुरक्षा परीक्षण दिनुहोस्", "Làm Bài kiểm tra An toàn", "参加安全测试", "安全テストを受ける", "Пройти тест по безопасности", "सुरक्षा परीक्षण दें"], 
    'results_header': ["Test Results", "테스트 결과", "Mga Resulta ng Pagsusulit", "Test Natijalari", "परीक्षण परिणाम", "Kết quả Bài kiểm tra", "测试结果", "テスト結果", "Результаты теста", "परीक्षण के परिणाम"], 
    'pass_message': ["✅ PASSED! Your score: {score}/{total} ({percentage}%)", "✅ 합격! 점수: {score}/{total} ({percentage}%)", "✅ NAKAPASA! Ang iyong puntos: {score}/{total} ({percentage}%)", "✅ O'TDI! Sizning natijangiz: {score}/{total} ({percentage}%)", "✅ उत्तीर्ण! तपाईंको अंक: {score}/{total} ({percentage}%)", "✅ ĐÃ QUA! Điểm của bạn: {score}/{total} ({percentage}%)", "✅ 通過! 你的分數: {score}/{total} ({percentage}%)", "✅ 合格! あなたのスコア: {score}/{total} ({percentage}%)", "✅ ПРОЙДЕНО! Ваш балл: {score}/{total} ({percentage}%)", "✅ उत्तीर्ण! आपका स्कोर: {score}/{total} ({percentage}%)"], 
    'fail_message': ["❌ FAILED. Your score: {score}/{total} ({percentage}%)", "❌ 불합격. 점수: {score}/{total} ({percentage}%)", "❌ BUMAGSAK. Ang iyong puntos: {score}/{total} ({percentage}%)", "❌ YIQILDI. Sizning natijangiz: {score}/{total} ({percentage}%)", "❌ असफल। तपाईंको अंक: {score}/{total} ({percentage}%)", "❌ THẤT BẠI. Điểm của bạn: {score}/{total} ({percentage}%)", "❌ 失败。你的分数: {score}/{total} ({percentage}%)", "❌ 不合格。あなたのスコア: {score}/{total} ({percentage}%)", "❌ ПРОВАЛЕНО. Ваш балл: {score}/{total} ({percentage}%)", "❌ असफल। आपका स्कोर: {score}/{total} ({percentage}%)"], 
    'history_updated_info': ["The history has been updated. You can go back to the dashboard.", "기록이 업데이트되었습니다. 대시보드로 돌아갈 수 있습니다.", "Na-update ang kasaysayan. Maaari kang bumalik sa dashboard.", "Tarix yangilandi. Boshqaruv paneliga qaytishingiz mumkin.", "इतिहास अद्यावधिक गरिएको छ। तपाईं ड्यासबोर्ïðð", "Lịch sử đã được cập nhật. Bạn có thể quay lại bảng điều khiển.", "历史已更新。你可以返回仪表板。", "履歴が更新されました。ダッシュボードに戻ることができます。", "История обновлена. Вы можете вернуться к панели управления.", "इतिहास अद्यतन किया गया है। आप डैशबोर्ड पर वापस जाते हैं।"], 
    'certificate_header': ["Certification", "수료증", "Sertipikasyon", "Sertifikatlash", "प्रमाणन", "Chứng nhận", "认证", "認定", "Сертификация", "प्रमाणन"], 
    'certificate_note': ["Note: A text-based download button is provided as a simulation.", "참고: 텍스트 기반 다운로드 버튼은 시뮬레이션으로 제공됩니다.", "Tandaan: Ang isang text-based na pindutan sa pag-download ay ibinigay bilang isang simulasyon.", "Eslatma: Matn asosidagi yuklab olish tugmasi simulyatsiya sifatida taqdim etilgan.", "नोट: पाठ-आधारित डाउनलोड बटन एक अनुकरणको रूपमा प्रदान गरिएको छ।", "Lưu ý: Một nút tải xuống dựa trên văn bản được cung cấp như là một mô phỏng.", "注意: 提供了基于文本的下载按钮作为模拟。", "注意: テキストベースのダウンロードボタンはシミュレーションとして提供されています。", "Примечание: Кнопка загрузки на основе текста предоставляется в качестве симуляции.", "शर्माण पत्र डाउनलोड बटन एक अनुकरण के रूप में प्रदान किया गया है।"], 
    'download_certificate_btn': ["Simulate Download Certificate", "수료증 다운로드 시뮬레이션", "Gayahin ang Download Certificate", "Sertifikatni Yuklab Olishni Simulyatsiya Qilish", "प्रमाणपत्र डाउनलोड अनुकरण गर्नुहोस्", "Mô phỏng Tải xuống Chứng chỉ", "模拟下载证书", "証明書ダウンロードをシミュレート", "Сымитировать загрузку сертификата", "प्रमाणपत्र डाउनलोड का अनुकरण करें"], 
    'go_to_dashboard_btn': ["➡️ Go to Dashboard", "➡️ 대시보드로 이동", "➡️ Pumunta sa Dashboard", "➡️ Boshqaruv Paneliga O'tish", "➡️ ड्यासबोर्ïðð", "➡️ Đi đến Bảng điều khiển", "➡️ 转到仪表板", "➡️ ダッシュボードへ", "➡️ Перейти к панели управления", "➡️ डैशबोर्ड पर जाएं"], 
    'answer_questions_header': ["Answer the Questions Below:", "아래 질문에 답하세요:", "Sagutin ang mga Tanong sa Ibaba:", "Quyidagi Savollarga Javob Bering:", "तलका प्रश्नहरूको उत्तर दिनुहोस्:", "Trả lời các Câu hỏi dưới đây:", "回答以下问题:", "以下の質問に答えてください:", "Ответьте на вопросы ниже:", "सुरक्षा परीक्षण दें"], 
    'submit_test_btn': ["Submit Test and Get Score", "테스트 제출 및 점수 확인", "Isumite ang Pagsusulit at Kunin ang Puntos", "Testni Topshirish va Natijani Olish", "परीक्षण पेश गर्नुहोस् और अंक प्राप्त करें", "Nộp Bài kiểm tra và Nhận Điểm", "提交测试并获取分数", "テストを提出してスコアを取得", "Отправить тест и получить балл", "परीक्षण जमा करें और स्कोर प्राप्त करें"], 
    'must_answer_all_error': ["Please answer all questions before submitting the test.", "테스트를 제출하기 전에 모든 질문에 답하세요.", "Pakiusap, sagutin ang lahat ng tanong bago isumite ang pagsusulit.", "Iltimos, testni topshirishdan oldin barcha savollarga javob bering.", "परीक्षण पेश गर्नु अघि कृपया सबै प्रश्नहरूको उत्तर दिनुहोस्।", "Vui lòng trả lời tất cả các câu hỏi trước khi nộp bài kiểm tra.", "在提交测试之前请回答所有问题。", "テストを提出する前に、すべての質問に答えてください。", "Пожалуйста, ответьте на все вопросы перед отправкой теста.", "कृपया सभी प्रश्नों का उत्तर दें।"], 
    'q_number': ["Question", "질문", "Tanong", "Savol", "प्रश्न", "Câu hỏi", "问题", "質問", "Вопрос", "प्रश्न"], 
    'welcome': ["Welcome", "환영합니다", "Maligayang pagdating", "Xush kelibsiz", "स्वागतम्", "Chào mừng", "欢迎", "ようこそ", "Добро пожаловать", "स्वागत है"], 
    
    # --- Verification Keys ---
    'verify_title': ["Certificate Verification", "수료증 확인", "Pagpapatunay ng Sertipiko", "Sertifikatni Tasdiqlash", "प्रमाणपत्र प्रमाणीकरण", "Xác minh Chứng chỉ", "证书验证", "証明書認証", "Проверка сертификата", "प्रमाण पत्र सत्यापन"], 
    'verify_name_label': ["Employee Name", "근로자 이름", "Pangalan ng Empleyado", "Xodimning Ismi", "कर्मचारीको नाम", "Tên Nhân viên", "员工姓名", "従業員名", "Имя сотрудника", "कर्मचारी का नाम"], 
    'verify_topic_label': ["Training Topic", "교육 주제", "Paksa ng Pagsasanay", "O'qitish Mavzusi", "तालिम विषय", "Chủ đề Đào tạo", "培训主题", "トレーニングトピック", "Тема обучения", "विषय"], 
    'verify_button': ["Verify Certificate", "수료증 확인", "Patunayan ang Sertipiko", "Sertifikatni Tasdiqlash", "प्रमाणपत्र प्रमाणित गर्नुहोस्", "Xác minh Chứng chỉ", "验证证书", "証明書を認証", "Проверить сертификат", "प्रमाण पत्र सत्यापन"], 
    'back_to_login_btn': ["⬅️ Back to Login", "⬅️ 로그인으로 돌아가기", "⬅️ Balik sa Login", "⬅️ Kirishga Qaytish", "⬅️ लगइनमा फर्कनुहोस्", "⬅️ Quay lại Đăng nhập", "⬅️ 返回登录", "⬅️ ログインに戻る", "⬅️ Вернуться к входу", "⬅️ लॉगिन पर वापस जाएं"], 
    'verification_success': ["✅ Certificate Found! {name} passed the '{topic}' training on {date}.", "✅ 수료증 발견! {name}님이 {date}에 '{topic}' 교육을 합격했습니다.", "✅ Sertipiko Natagpuan! Si {name} ay nakapasa sa pagsasanay na '{topic}' noong {date}.", "✅ Sertifikat Topildi! {name} '{topic}' mashg'ulotini {date} da o'tkazdi.", "✅ प्रमाणपत्र फेला पर्यो! {name} ले {date} मा '{topic}' तालिममा उत्तीर्ण गर्नुभयो।", "✅ Tìm thấy Chứng chỉ! {name} đã vượt qua khóa đào tạo '{topic}' vào {date}.", "✅ 证书找到! {name} 于 {date} 通过了 '{topic}' 培训。", "✅ 証明書が見つかりました! {name}さんは{date}に'{topic}'トレーニングに合格しました。", "✅ Сертификат найден! {name} прошел обучение по теме '{topic}' {date}.", "✅ प्रमाणपत्र मिला! {name} ने {date} को '{topic}' प्रशिक्षण पास किया।"], 
    'verification_not_found': ["❌ Certificate Not Found. Please check the name and topic.", "❌ 수료증을 찾을 수 없습니다. 이름과 주제를 확인하세요.", "❌ Sertipiko Hindi Natagpuwan. Pakisuri ang pangalan at paksa.", "❌ Sertifikat topilmadi. Ism va mavzuni tekshiring.", "❌ प्रमाणपत्र फेला परेन। कृपया नाम र विषय जाँच गर्नुहोस्।", "❌ Không tìm thấy Chứng chỉ. Vui lòng kiểm tra tên và chủ đề.", "❌ 证书未找到。请检查姓名和主题。", "❌ 証明書が見つかりません。名前とトピックを確認してください。", "❌ Сертификат не найден. Пожалуйста, проверьте имя и тему.", "❌ प्रमाणपत्र नहीं मिला। कृपया नाम और विषय की जांच करें।"], 
    'verification_fail_error': ["⚠️ Training Found, but the score ({score}%) was below the passing threshold (70%).", "⚠️ 교육 기록은 찾았으나, 점수({score}%)가 합격 기준(70%) 미만입니다.", "⚠️ Pagsasanay Natagpuan, ngunit ang puntos ({score}%) ay mas mababa sa kinakailangang (70%).", "⚠️ O'qitish Topildi, ammo natija ({score}%) o'tish chegarasidan (70%) past.", "⚠️ तालिम फेला पर्यो, तर अंक ({score}%) उत्तीर्ण थ्रेसहोल्ड (70%) भन्दा कम थियो।", "⚠️ Tìm thấy Đào tạo, nhưng điểm ({score}%) dưới ngưỡng đạt (70%).", "⚠️ 找到培训, 但分数 ({score}%) 低于通过门槛 (70%)。", "⚠️ トレーニングは見つかりましたが、スコア ({score}%) は合格基準 (70%) を下回っていました。", "⚠️ Обучение найдено, но балл ({score}%) ниже проходного порога (70%).", "⚠️ प्रशिक्षण मिला, लेकिन स्कोर ({score}%) उत्तीर्ण सीमा (70%) से कम था।"], 
    # New key for unselected option placeholder
    'select_option_placeholder': ["- Select an option...", "- 옵션을 선택하세요...", "- Pumili ng opsyon...", "- Variant tanlang...", "- एउटा विकल्प चयन गर्नुहोस्...", "- Chọn một tùy chọn...", "- 选择一个选项...", "- オプションを選択...", "- Выберите вариант...", "- एक विकल्प का चयन करें..."],
    'select_topic_placeholder': ["Select a topic...", "주제를 선택하세요...", "Pumili ng paksa...", "Mavzuni tanlang...", "एक विषय चयन गर्नुहोस्...", "Chọn một chủ đề...", "选择一个主题...", "トピックを選択...", "Выберите тему...", "एक विषय का चयन करें..."],

    # --- NEW Topic Translations (7 Topics) ---
    'topic_general_safety': ["General Workplace Safety", "일반 작업장 안전", "Pangkalahatang Kaligtasan sa Trabaho", "Umumiy Ish Joyi Xavfsizligi", "सामान्य कार्यस्थल सुरक्षा", "An toàn Chung tại Nơi làm việc", "一般工作场所安全", "一般的な職場での安全", "Общая безопасность на рабочем месте", "सामान्य कार्यस्थल सुरक्षा"],
    'topic_fire_chemical': ["Fire & Chemical Safety", "화재 및 화학물질 안전", "Kaligtasan sa Sunog at Kemikal", "Yong'in va Kimyoviy Xavfsizligi", "आगो र रसायनिक सुरक्षा", "An toàn Cháy nổ & Hóa chất", "消防与化学品安全", "火災および化学物質の安全", "Пожарная и химическая безопасность", "आग और रासायनिक सुरक्षा"],
    'topic_ppe': ["Personal Protective Equipment (PPE)", "개인 보호 장비 (PPE)", "Personal Protective Equipment (PPE)", "Shaxsiy Himoya Vositalari (SHHV)", "व्यक्तिगत सुरक्षा उपकरण (PPE)", "Thiết bị Bảo hộ Cá nhân (PPE)", "个人防护设备 (PPE)", "個人用保護具 (PPE)", "Средства индивидуальной защиты (СИЗ)", "व्यक्तिगत सुरक्षा उपकरण (PPE)"],
    'topic_machine_equipment': ["Machine & Equipment Safety", "기계 및 장비 안전", "Kaligtasan sa Makina at Kagamitan", "Mashina va Uskunalar Xavfsizligi", "मेसिन र उपकरण सुरक्षा", "An toàn Máy móc & Thiết bị", "机器和设备安全", "機械および設備の安全", "Безопасность машин и оборудования", "मशीन और उपकरण सुरक्षा"],
    'topic_electrical_safety': ["Electrical Safety", "전기 안전", "Kaligtasan sa Elektrikal", "Elektr Xavfsizligi", "विद्युत सुरक्षा", "An toàn Điện", "电气安全", "電気の安全", "Электробезопасность", "विद्युत सुरक्षा"],
    'topic_health_first_aid': ["Health & First Aid", "건강 및 응급 처치", "Kalusugan at Unang Tulong", "Sog'liq va Birinchi Yordam", "स्वास्थ्य र प्राथमिक उपचार", "Sức khỏe & Sơ cứu", "健康与急救", "健康と応急処置", "Здоровье и первая помощь", "स्वास्थ्य और प्राथमिक चिकित्सा"],
    'topic_psychosocial': ["Psychosocial & Communication", "심리사회적 및 의사소통", "Sikolohikal at Komunikasyon", "Psixososial va Aloqa", "मनोसामाजिक र सञ्चार", "Tâm lý xã hội & Giao tiếp", "社会心理与沟通", "社会心理とコミュニケーション", "Психосоциальная поддержка и связь", "मनोसामाजिक और संचार"],

}


# --- Helper Functions ---

def _get_lang_index():
    """Returns the index for the current language code in the TRANSLATIONS lists."""
    # This must be maintained manually based on the TRANSLATIONS list order
    lang_codes = list(LANGUAGES.keys())
    return lang_codes.index(st.session_state.get('lang_code', 'fil'))

def _get_translate(key):
    """Retrieves the translated string for a given key."""
    lang_idx = _get_lang_index()
    # Safely return the translation or the English default if key is missing or index is out of range
    try:
        return TRANSLATIONS[key][lang_idx]
    except (KeyError, IndexError):
        # Fallback to English (index 0)
        return TRANSLATIONS.get(key, ["MISSING_KEY"])[0]

def _set_view(view):
    """Changes the current application view and triggers a rerun."""
    st.session_state['current_view'] = view
    st.rerun()

def _set_lang():
    """Callback function to change language."""
    # Use the key of the selectbox to retrieve its value
    st.session_state['lang_code'] = st.session_state.lang_select
    # The view functions will handle re-rendering based on session state

def language_selector_sidebar():
    """Renders the language icon and dropdown selector in the sidebar."""
    st.sidebar.markdown("---")
    st.sidebar.markdown(f"**{_get_translate('language_selection')}**")
    st.sidebar.selectbox(
        _get_translate('select_language_placeholder'),
        options=list(LANGUAGES.keys()),
        format_func=lambda x: LANGUAGES[x],
        key='lang_select', 
        index=list(LANGUAGES.keys()).index(st.session_state.get('lang_code', 'fil')),
        on_change=_set_lang,
        label_visibility='collapsed' 
    )
    st.sidebar.markdown("---")
    
def get_test_questions_from_gemini(topic, num_questions):
    """Calls Gemini to generate a test based on a topic or uses dummy data if API key is missing."""
    
    if not client:
        # Dummy data when API is unavailable
        st.warning("Using dummy test data because GEMINI_API_KEY is not set.")
        # Ensure dummy data is always the requested length for robust testing
        dummy_questions = [
            {
                "question": f"What is the most basic safety procedure for working with the topic: {topic}?",
                "options": {"A": "Follow instructions", "B": "Take a break", "C": "Eat lunch", "D": "Leave early"},
                "answer": "A"
            },
            {
                "question": f"What is the first step when reporting an incident related to {topic}?",
                "options": {"A": "Call a friend", "B": "Inform your supervisor", "C": "Go home", "D": "Wait until tomorrow"},
                "answer": "B"
            },
            {
                "question": f"Which is a critical piece of safety equipment for general workplace safety?",
                "options": {"A": "Smartphone", "B": "Safety Glasses", "C": "Coffee Cup", "D": "Headphones"},
                "answer": "B"
            },
        ]
        
        # Extend or truncate to match requested num_questions
        if num_questions > len(dummy_questions):
            for i in range(len(dummy_questions), num_questions):
                 dummy_questions.append({
                    "question": f"Dummy Question {i+1} for {topic}?",
                    "options": {"A": "Yes", "B": "No", "C": "Maybe", "D": "Always"},
                    "answer": "A" if i % 2 == 0 else "B"
                })
        return dummy_questions[:num_questions]


    # This prompt asks for JSON output for easy parsing
    prompt = f"""
    You are an expert in worker safety training.
    Create a multiple-choice safety test with exactly {num_questions} questions
    based on the topic: '{topic}'.
    The questions must have 4 options (A, B, C, D) and specify the correct answer.
    The test questions must be designed for foreign workers with diverse language backgrounds.
    
    Output the result as a single JSON array, where each object has the following keys:
    "question": The question text.
    "options": A dictionary of options, e.g., {{"A": "Option A", "B": "Option B", "C": "Option C", "D": "Option D"}}.
    "answer": The letter of the correct option (e.g., "A", "B", "C", or "D").
    """
    
    # --- Implement Retry Logic for API errors ---
    MAX_RETRIES = 3
    for attempt in range(MAX_RETRIES):
        try:
            response = client.models.generate_content(
                model='gemini-2.5-flash',
                contents=prompt
            )
            
            # Attempt to parse the text as JSON
            json_text = re.sub(r'```json|```', '', response.text.strip())
            return json.loads(json_text)

        except APIError as e:
            # Check for 503 UNAVAILABLE or other retryable errors
            if '503 UNAVAILABLE' in str(e) or '429' in str(e):
                if attempt < MAX_RETRIES - 1:
                    wait_time = 2 ** attempt + random.random()
                    st.warning(f"API temporarily unavailable (Attempt {attempt + 1}/{MAX_RETRIES}). Retrying in {wait_time:.1f} seconds...")
                    time.sleep(wait_time)
                    continue 
                else:
                    st.error(f"Error generating test: {e}. All retries failed. Please try again later.")
                    return None
            else:
                st.error(f"Error generating test: {e}. Please check the topic and try again.")
                return None
        
        except json.JSONDecodeError as e:
            st.error(f"Error parsing model output: The model did not return valid JSON. Error: {e}")
            return None
            
        except Exception as e:
            st.error(f"An unexpected error occurred: {e}")
            return None
            
    return None 

def certificate_generator(name, topic_display, date):
    """Generates a text-based certificate content."""
    cert_text = (
        f"==============================================================\n"
        f"| {_get_translate('title').upper()} - {_get_translate('certificate_header').upper()}\n"
        f"==============================================================\n"
        f"| {_get_translate('verify_topic_label')}: {topic_display}\n"
        f"| \n"
        f"| {_get_translate('verify_name_label')}: {name}\n"
        f"| \n"
        f"| {_get_translate('passed').upper()} on: {date}\n"
        f"| \n"
        f"| This certifies that {name} has successfully completed the\n"
        f"| worker safety training module: '{topic_display}'\n"
        f"| \n"
        f"| ________________________\n"
        f"| Training Manager Signature\n"
        f"==============================================================\n"
    )
    return cert_text

# --- View Functions ---

def login_view():
    """The initial login and language selection view."""
    
    # RENDER LANGUAGE SELECTOR IN SIDEBAR
    language_selector_sidebar()
    
    st.title(_get_translate('title'))
    st.subheader(_get_translate('subtitle'))

    # Login Form
    with st.form("login_form"):
        st.markdown(f"### {_get_translate('welcome')}, {_get_translate('enter_name_prompt')}")
        
        name = st.text_input(
            _get_translate('name_placeholder'), 
            key='username_input', 
            label_visibility='collapsed'
        )
        
        col1, col2 = st.columns([1, 10])
        with col1:
            # Button uses type='primary', which is now forced to blue by CSS
            start_button = st.form_submit_button(_get_translate('start_training_btn'), type='primary')

        if start_button:
            if name and name.strip():
                st.session_state['logged_in_user'] = name.strip()
                _set_view('dashboard')
            else:
                st.error(_get_translate('invalid_name_error'))
                
    # Footer button for verification (OUTSIDE the form)
    col1, col2 = st.columns([1, 10])
    with col1:
        if st.button(_get_translate('footer_verify')):
            _set_view('verify')

def verify_view():
    """View for verifying training certificates."""
    
    # RENDER LANGUAGE SELECTOR IN SIDEBAR
    language_selector_sidebar()
    
    st.title(_get_translate('verify_title'))

    # Simple form for verification
    with st.form("verification_form"):
        st.subheader(_get_translate('verify_title'))

        verify_name = st.text_input(f"*{_get_translate('verify_name_label')}*")
        verify_topic = st.text_input(f"*{_get_translate('verify_topic_label')}*")
        
        # Button uses type='primary', which is now forced to blue by CSS
        verify_button = st.form_submit_button(_get_translate('verify_button'), type='primary')
        
        if verify_button:
            found = False
            # Normalize inputs for robust comparison
            norm_name = verify_name.strip().lower()
            # Note: Verification checks against the English topic name stored in history
            norm_topic = verify_topic.strip().lower() 
            
            for entry in st.session_state['history']:
                # Compare against the English topic ('topic') and the user's name
                if entry['name'].lower() == norm_name and entry['topic'].lower() == norm_topic:
                    found = True
                    if entry['passed']:
                        st.success(_get_translate('verification_success').format(
                            name=entry['name'], 
                            topic=entry['topic_display'], 
                            date=entry['date']
                        ))
                    else:
                        st.warning(_get_translate('verification_fail_error').format(
                            score=entry['score']
                        ))
                    break
            
            if not found:
                st.error(_get_translate('verification_not_found'))
        
    st.markdown("---")
    if st.button(_get_translate('back_to_login_btn')):
        _set_view('login')

def dashboard_view():
    """The main user dashboard with training modules and history."""
    
    # RENDER LANGUAGE SELECTOR IN SIDEBAR
    language_selector_sidebar()
    
    # Sidebar: User Info and Logout
    st.sidebar.markdown(f"**{_get_translate('welcome')}, {st.session_state['logged_in_user']}!**")
    if st.sidebar.button(_get_translate('logout_btn')):
        st.session_state['logged_in_user'] = None
        _set_view('login')
        
    # Main content
    st.title(_get_translate('dashboard_header'))
    st.write(f"*{_get_translate('dashboard_subtext')}*")

    st.markdown("---")

    # --- 1. Start Training Button ---
    # This button leads directly to the test maker view
    # Button uses type='primary', which is now forced to blue by CSS
    if st.button(
        _get_translate('test_maker_title'), 
        key='go_to_test_maker', 
        type='primary', 
        use_container_width=True
    ):
        _set_view('test_maker')
    
    st.markdown("---")
    
    # --- 2. Training History ---
    st.header(_get_translate('history_title'))
    
    user_history = [
        h for h in st.session_state['history'] 
        if h['name'] == st.session_state['logged_in_user']
    ]
    
    if not user_history:
        st.info(_get_translate('no_history'))
    else:
        # Display history in a table (DataFrame) - Headers and Status are translated
        history_data = [
            {
                # Translated table column header
                _get_translate('topic_label').replace(':', ''): h['topic_display'], 
                # Translated results column header + Translated status (PASSED/FAILED)
                _get_translate('results_header'): f"{h['score']}% ({_get_translate('passed') if h['passed'] else _get_translate('failed')})", 
                "Date": h['date']
            } 
            for h in user_history
        ]
        
        # Display the DataFrame
        st.dataframe(history_data, use_container_width=True, hide_index=True)


def test_maker_view():
    """View for selecting a training topic and generating a new test."""

    # RENDER LANGUAGE SELECTOR IN SIDEBAR
    language_selector_sidebar()
    
    if st.sidebar.button(_get_translate('back_to_dashboard_btn')):
        _set_view('dashboard')
    
    st.title(_get_translate('test_maker_title'))
    st.markdown("---")

    # --- API Key Warning ---
    if not client:
        st.warning(_get_translate('api_key_warning'))
    
    st.header(_get_translate('test_settings_header'))

    with st.form("test_generation_form"):
        
        # 1. Prepare topic options (map English key to translated display name)
        topic_options_map = {
            _get_translate(key): key 
            for key in PREDEFINED_TOPICS
        }
        translated_topic_options = list(topic_options_map.keys())
        
        selected_topic_display = st.selectbox(
            f"{_get_translate('topic_area_label')}",
            options=translated_topic_options,
            index=0, 
            key='topic_select_display', # The displayed (translated) topic
        )
        
        # 2. Determine the internal (English) topic string to send to Gemini
        # Get the English key from the map
        selected_key = topic_options_map[selected_topic_display]
        
        # Get the English string (index 0) to use for the prompt
        topic_prompt_string = TRANSLATIONS[selected_key][0]
        
        # 3. Number of Questions
        num_questions = st.select_slider(
            f"{_get_translate('num_questions_label')}",
            options=range(1, 11),
            value=5
        )
        
        # Button uses type='primary', which is now forced to blue by CSS
        generate_button = st.form_submit_button(
            _get_translate('generate_btn'), 
            type='primary' 
        )
        
        if generate_button:
            # Check for selected topic before generation
            if not selected_topic_display:
                st.error(_get_translate('no_topic_warning'))
                return
                
            spinner_topic = selected_topic_display
            with st.spinner(_get_translate('generating_msg').format(num=num_questions, topic=spinner_topic)):
                
                # Use the English string for the Gemini prompt (topic_prompt_string)
                test_data = get_test_questions_from_gemini(topic_prompt_string, num_questions)
            
            if test_data:
                st.session_state['test_data'] = test_data
                # Store the *English* topic for robust history/verification
                st.session_state['test_topic'] = topic_prompt_string 
                # Store the *Display* (translated) topic for history table display
                st.session_state['test_topic_display'] = selected_topic_display 
                st.session_state['total_questions'] = len(test_data)
                st.session_state['user_answers'] = {} # Reset answers for new test
                _set_view('take_test')


def take_test_view():
    """View for the user to take the generated safety test."""
    
    # RENDER LANGUAGE SELECTOR IN SIDEBAR
    language_selector_sidebar()
    
    # Back to Dashboard button should be in the sidebar
    if st.sidebar.button(_get_translate('back_to_dashboard_btn')):
        _set_view('dashboard')
        
    test_topic = st.session_state.get('test_topic', 'General Safety')
    # Use the stored translated topic name for display
    display_topic = st.session_state.get('test_topic_display', test_topic) 
    
    st.title(_get_translate('take_test_title'))
    st.subheader(f"**{_get_translate('topic_label')}** {display_topic}")
    st.markdown("---")
    
    test_data = st.session_state.get('test_data', [])
    total_questions = st.session_state.get('total_questions', 0)
    
    if not test_data:
        st.error("Error: Test data not found. Please return to the dashboard and try again.")
        return

    # Use a constant for the unselected key
    UNSELECTED_KEY_PREFIX = 'NONE_SELECTED_'
    
    with st.form("test_form"):
        st.header(_get_translate('answer_questions_header'))
        
        # Collect answers in session state
        for i, q in enumerate(test_data):
            question_key = f"q_{i}"
            
            # 1. Prepare options
            options_keys = list(q['options'].keys()) # e.g., ['A', 'B', 'C', 'D']
            
            # 2. Add placeholder option key/value
            placeholder_key = UNSELECTED_KEY_PREFIX + str(i)
            
            # 3. Create map for display/format function
            display_options_map = {k: f"{k}. {q['options'][k]}" for k in options_keys}
            display_options_map[placeholder_key] = _get_translate('select_option_placeholder') # Translated placeholder
            
            options_for_radio = [placeholder_key] + options_keys
            
            # Format function to handle both regular and placeholder keys
            def format_radio_option(key):
                return display_options_map.get(key, key) 

            # Initialize answer state if not present (or use previous selection if re-running form)
            if question_key not in st.session_state['user_answers']:
                st.session_state['user_answers'][question_key] = placeholder_key

            st.markdown(f"#### {_get_translate('q_number')} {i+1} / {total_questions}")
            st.markdown(f"**{q['question']}**")
            
            # Use the session state value to set the radio button's current selection index
            current_index = options_for_radio.index(st.session_state['user_answers'][question_key])

            st.session_state['user_answers'][question_key] = st.radio(
                "Options",
                options=options_for_radio,
                format_func=format_radio_option,
                key=question_key,
                index=current_index,
                label_visibility='collapsed'
            )
            st.markdown("---")

        # Button uses type='primary', which is now forced to blue by CSS
        submit_button = st.form_submit_button(_get_translate('submit_test_btn'), type='primary')

        if submit_button:
            # CRITICAL CHECK: Check if any question still has the placeholder selected
            if any(st.session_state['user_answers'][f"q_{i}"].startswith(UNSELECTED_KEY_PREFIX) for i in range(total_questions)):
                st.error(_get_translate('must_answer_all_error'))
                return
            
            # Scoring logic
            score = 0
            for i, q in enumerate(test_data):
                user_answer_key = f"q_{i}"
                correct_answer = q['answer']
                
                # Check for correct answer
                if st.session_state['user_answers'][user_answer_key] == correct_answer:
                    score += 1

            percentage = round((score / st.session_state['total_questions']) * 100)
            
            # Update history
            st.session_state['history'].append({
                'name': st.session_state['logged_in_user'], 
                # Store the full, original English topic for robust verification
                'topic': st.session_state['test_topic'],
                # Store the user-friendly display name (translated)
                'topic_display': st.session_state['test_topic_display'],
                'score': percentage,
                'passed': percentage >= 70,
                'date': datetime.now().strftime('%Y-%m-%d %H:%M')
            })
            
            # --- FIX APPLIED HERE: Set all required results state and change view ---
            st.session_state['score'] = score
            st.session_state['percentage'] = percentage
            _set_view('results') # Correctly changes the view state and triggers rerun.


def results_view():
    """View to display test results and offer certificate/dashboard navigation."""
    
    # RENDER LANGUAGE SELECTOR IN SIDEBAR
    language_selector_sidebar()
    
    st.title(_get_translate('results_header'))
    
    # --- FIX APPLIED HERE: Ensure safe retrieval of all required keys to avoid KeyError ---
    score = st.session_state.get('score', 0)
    # Use .get() for robustness, and default total to 1 to prevent division by zero in case of error
    total = st.session_state.get('total_questions', 1) 
    percentage = st.session_state.get('percentage', 0)
    
    passed = percentage >= 70
    
    
    if passed:
        # Message is translated
        message = _get_translate('pass_message').format(score=score, total=total, percentage=percentage)
        st.success(message)
        st.balloons()
    else:
        # Message is translated
        message = _get_translate('fail_message').format(score=score, total=total, percentage=percentage)
        st.error(message)

    st.markdown("---")
    # Info is translated
    st.info(_get_translate('history_updated_info'))
    
    col1, col2 = st.columns(2)
    with col1:
        # Button is translated
        if st.button(_get_translate('go_to_dashboard_btn')):
            # --- FIX: Clear temporary test-related state before going to dashboard ---
            keys_to_delete = ['test_data', 'user_answers', 'score', 'percentage', 'test_topic', 'test_topic_display', 'total_questions']
            for key in keys_to_delete:
                if key in st.session_state:
                    del st.session_state[key]
            # --------------------------------------------------------------------------
            _set_view('dashboard')
            
    with col2:
        if passed:
            # Button is translated (type='primary' ensures it is blue due to CSS override)
            if st.button(_get_translate('certificate_header'), type='primary'): 
                _set_view('certificate')
        else:
            # Button is translated (but disabled)
            st.button(_get_translate('certificate_header'), disabled=True)

def certificate_view():
    """View to display the certificate and offer download."""
    
    # RENDER LANGUAGE SELECTOR IN SIDEBAR
    language_selector_sidebar()

    st.title(_get_translate('certificate_header'))
    
    # Get the most recent passing entry for the certificate
    user_history = st.session_state['history']
    latest_pass = next(
        (h for h in reversed(user_history) 
         if h['name'] == st.session_state['logged_in_user'] and h['passed']), 
        None
    )
    
    if not latest_pass:
        st.warning("No passing certificate found.")
        if st.button(_get_translate('go_to_dashboard_btn')):
            _set_view('dashboard')
        return

    name = latest_pass['name']
    topic_display = latest_pass['topic_display']
    date = latest_pass['date']
    
    # Certificate content is generated using translated keys for labels
    cert_content = certificate_generator(name, topic_display, date)

    # Display simulated certificate in a code block
    st.code(cert_content, language='text')

    st.markdown("---")
    # Note is translated
    st.info(f"*{_get_translate('certificate_note')}*")
    
    col1, col2 = st.columns(2)
    with col1:
        # Download button label is translated
        st.download_button(
            label=_get_translate('download_certificate_btn'),
            data=cert_content,
            file_name=f"{name.replace(' ', '_')}_Certificate_{topic_display.replace(' ', '_')}.txt",
            mime="text/plain"
        )
    with col2:
        # Button is translated
        if st.button(_get_translate('go_to_dashboard_btn')):
            _set_view('dashboard')


# --- Main App Logic ---

# Use explicit conditional checks for robustness
current_view = st.session_state.get('current_view', 'login')

if current_view == 'login':
    login_view()
elif current_view == 'verify':
    verify_view()
elif current_view == 'dashboard':
    dashboard_view()
elif current_view == 'test_maker':
    test_maker_view()
elif current_view == 'take_test':
    if st.session_state.get('test_data'):
        take_test_view()
    else:
        # Redirect if test data is missing
        st.session_state['current_view'] = 'dashboard'
        st.rerun()
elif current_view == 'results':
    results_view()
elif current_view == 'certificate':
    certificate_view()
else:
    # Default fallback view
    _set_view('login')