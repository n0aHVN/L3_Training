"""Eight made-up incidents. Each has five logs of 60 lines and the error codes that a correct answer must name."""
SUBSYSTEMS = ["auth", "cart", "payment", "mail", "db"]
ERRORS = {
    "AUTH-401": "auth: token signing key expired", "CART-12": "cart: session store full",
    "PAY-502": "payment: charge failed, database did not answer", "MAIL-550": "mail: sender address rejected",
    "DB-101": "db: connection pool exhausted (size=5)", "AUTH-77": "auth: user lookup failed, database did not answer",
    "CART-31": "cart: price service returned an old schema",
}
CASES = [
    {"id": "login", "report": "Khách không đăng nhập được từ 10 giờ.", "codes": ["AUTH-401"]},
    {"id": "cart", "report": "Giỏ hàng bị trống sau khi thêm sản phẩm.", "codes": ["CART-12"]},
    {"id": "mail", "report": "Email xác nhận đơn không tới khách.", "codes": ["MAIL-550"]},
    {"id": "db", "report": "Giám sát báo database trả lời rất chậm.", "codes": ["DB-101"]},
    {"id": "old_price", "report": "Giỏ hàng hiện sai giá.", "codes": ["CART-31"]},
    {"id": "checkout", "report": "Khách không đặt hàng được, chưa rõ lỗi ở khâu nào. Tìm mọi hệ con có lỗi.",
     "codes": ["DB-101", "PAY-502"]},
    {"id": "everything_slow", "report": "Cả đăng nhập lẫn thanh toán đều lỗi cùng lúc. Tìm mọi hệ con có lỗi.",
     "codes": ["AUTH-77", "DB-101", "PAY-502"]},
    {"id": "no_order_mail", "report": "Có khách mất giỏ hàng, có khách không nhận được email. Tìm mọi hệ con có lỗi.",
     "codes": ["CART-12", "MAIL-550"]},
]


# The log of one subsystem in one case: normal lines, one harmless warning, and the error if there is one.
def log_of(case: dict, name: str) -> str:
    lines = [f"10:{i:02d} {name} INFO request {2000 + i} done in {20 + i % 9} ms" for i in range(60)]
    lines[11] = f"10:11 {name} WARN {name.upper()}-9 one slow request, recovered"
    for code in case["codes"]:
        if ERRORS[code].startswith(f"{name}:"):
            lines[37] = f"10:37 {name} ERROR {code} {ERRORS[code].split(': ', 1)[1]}"
    return "\n".join(lines)
