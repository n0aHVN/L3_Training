# ADR: chọn routing hay orchestrator-workers (viết trước khi đo)

**Bối cảnh.** Phân loại sự cố của một cửa hàng online có 5 hệ con: auth, cart, payment, mail, db. Mỗi hệ con có log riêng. Đa số sự cố chỉ rõ một hệ con; một số ít mô tả mơ hồ hoặc lan qua nhiều hệ con.

**Quyết định.** Routing trước. Chỉ khi router trả về `complex` thì mới dùng orchestrator-workers.

| Phương án | Khi nào hợp | Vì sao chọn hoặc không |
|---|---|---|
| Chỉ routing (một worker) | Loại việc đã biết trước | Rẻ nhất, nhưng chỉ xem được một log nên bỏ sót sự cố lan nhiều hệ con |
| Một agent đọc mọi log | Ít log, log ngắn | Đơn giản, nhưng context phình theo số log |
| Orchestrator cho mọi việc | Việc con không biết trước | Lãng phí với sự cố đơn giản |
| **Routing, rồi orchestrator khi `complex`** | Hỗn hợp như ở đây | **Chọn**: trả tiền điều phối chỉ khi cần |

**Mức công sức viết trong code:** việc đơn giản 1 worker; việc phức tạp 2 đến 4 worker, không bao giờ quá 4; worker không được giao việc tiếp.

**Dự đoán:** routing sai hết các ca phức tạp; phương án được chọn đúng nhiều hơn routing, và rẻ hơn orchestrator cho mọi việc. Một agent đọc mọi log có thể cũng đúng, vì log ở đây còn ngắn.

**Khi nào xem lại:** nếu một agent đọc mọi log đúng bằng mà rẻ hơn, thì chọn nó cho cỡ log này.
