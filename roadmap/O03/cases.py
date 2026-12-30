"""Ten made-up releases. Each fact comes from one worker: T = tests, S = security, P = performance."""
# "level" is the answer key used by code. The generator and the evaluator never see it.
CASES = [
    {"id": "checkout", "facts": {
        "T1": ("ok", "214 trên 214 test đạt."), "S1": ("blocker", "Thư viện jwt 2.8 có lỗ hổng mức cao chưa vá; bản 2.9 đã sửa."),
        "P1": ("warning", "p95 là 480 ms, ngưỡng là 500 ms, bản trước là 300 ms.")}},
    {"id": "search", "facts": {
        "T1": ("ok", "120 trên 120 test đạt."), "S1": ("ok", "Không có lỗ hổng mới."),
        "P1": ("ok", "p95 là 210 ms, ngưỡng là 400 ms, bản trước là 215 ms.")}},
    {"id": "mail", "facts": {
        "T1": ("warning", "88 trên 90 test đạt; 2 test chập chờn, chạy lại thì đạt."), "S1": ("ok", "Không có lỗ hổng mới."),
        "P1": ("warning", "Worker hiệu năng không trả kết quả vì hết thời gian.")}},
    {"id": "login", "facts": {
        "T1": ("blocker", "57 trên 60 test đạt; 3 test đăng nhập trượt cả 3 lần chạy."), "S1": ("ok", "Không có lỗ hổng mới."),
        "P1": ("ok", "p95 là 150 ms, ngưỡng là 300 ms.")}},
    {"id": "report", "facts": {
        "T1": ("ok", "45 trên 45 test đạt."), "S1": ("warning", "1 lỗ hổng mức thấp trong công cụ build, không nằm trong bản chạy thật."),
        "P1": ("ok", "Xuất 10000 dòng mất 4 giây, ngưỡng là 10 giây.")}},
    {"id": "upload", "facts": {
        "T1": ("ok", "73 trên 73 test đạt."), "S1": ("warning", "Khoá API của môi trường thử hết hạn sau 5 ngày."),
        "P1": ("blocker", "Tải file 50 MB mất 42 giây, ngưỡng là 30 giây.")}},
]
# Written after the evaluator was changed and before it ran on them, so they show how it does on new cases.
HOLDOUT = [
    {"id": "coupon", "facts": {
        "T1": ("blocker", "31 trên 32 test đạt; test tính tiền giảm giá trượt ở mọi lần chạy."), "S1": ("ok", "Không có lỗ hổng mới."),
        "P1": ("ok", "p95 là 90 ms, ngưỡng là 200 ms.")}},
    {"id": "profile", "facts": {
        "T1": ("ok", "64 trên 64 test đạt."), "S1": ("warning", "Worker bảo mật không trả kết quả vì lỗi mạng."),
        "P1": ("ok", "p95 là 120 ms, ngưỡng là 250 ms.")}},
    {"id": "chat", "facts": {
        "T1": ("ok", "150 trên 150 test đạt."), "S1": ("blocker", "Lỗ hổng mức cao cho phép đọc tin nhắn của người khác, chưa có bản vá."),
        "P1": ("ok", "p95 là 80 ms, ngưỡng là 100 ms.")}},
    {"id": "help", "facts": {
        "T1": ("ok", "12 trên 12 test đạt."), "S1": ("ok", "Không có lỗ hổng mới."),
        "P1": ("ok", "Trang mở trong 1 giây, ngưỡng là 3 giây.")}},
]
POLICY = ("CHẶN nếu có lỗ hổng mức cao chưa vá, test chức năng chính trượt, hoặc vượt ngưỡng hiệu năng. "
          "CÓ ĐIỀU KIỆN nếu không có lỗi chặn nhưng còn bất kỳ rủi ro nào, kể cả mức thấp, hoặc thiếu báo cáo. "
          "Còn lại là PHÁT HÀNH.")


# The facts as the models see them: id and text only.
def facts_text(case: dict) -> str:
    return "\n".join(f"[{key}] {text}" for key, (_, text) in case["facts"].items())


# The facts of the given levels.
def ids(case: dict, *levels: str) -> set:
    return {key for key, (level, _) in case["facts"].items() if level in levels}


# The decision that follows from the policy once every fact has a level.
def decide(levels) -> str:
    return "CHẶN" if "blocker" in levels else "CÓ ĐIỀU KIỆN" if "warning" in levels else "PHÁT HÀNH"


# The right decision according to the answer key.
def right_decision(case: dict) -> str:
    return decide([level for level, _ in case["facts"].values()])
