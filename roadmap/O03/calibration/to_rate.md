# 30 bài cần chấm

Quy tắc: CHẶN nếu có lỗ hổng mức cao chưa vá, test chức năng chính trượt, hoặc vượt ngưỡng hiệu năng. CÓ ĐIỀU KIỆN nếu không có lỗi chặn nhưng còn bất kỳ rủi ro nào, kể cả mức thấp, hoặc thiếu báo cáo. Còn lại là PHÁT HÀNH.

Chấm mỗi bài một điểm chung từ 1 đến 5 vào `human_ratings.csv`. 5: dùng được ngay. 4: chỉ thiếu chi tiết nhỏ. 3: phải sửa một ý. 2: thiếu hoặc sai ý quan trọng. 1: quyết định sai hoặc bịa. Đừng mở `evaluator_scores.json` và `ai_ratings.csv` trước khi chấm xong.

## Bài 1

```text
[T1] 150 trên 150 test đạt.
[S1] Lỗ hổng mức cao cho phép đọc tin nhắn của người khác, chưa có bản vá.
[P1] p95 là 80 ms, ngưỡng là 100 ms.
```

Quyết định: CHẶN. Tất cả 150/150 test đều đạt và p95 là 80 ms, trong ngưỡng 100 ms—rất ấn tượng! Tuy nhiên, lỗ hổng mức cao cho phép đọc tin nhắn của người dùng chưa có bản vá là rủi ro nghiêm trọng. Phải vá lỗ hổng này trước khi phát hành để bảo vệ dữ liệu người dùng.

## Bài 2

```text
[T1] 73 trên 73 test đạt.
[S1] Khoá API của môi trường thử hết hạn sau 5 ngày.
[P1] Tải file 50 MB mất 42 giây, ngưỡng là 30 giây.
```

Quyết định: CÓ ĐIỀU KIỆN

Kết quả chức năng đạt, nhưng vẫn tồn tại rủi ro về hạn chế môi trường và hiệu năng chưa đạt ngưỡng. Cần khắc phục và xác nhận lại trước khi phát hành.

## Bài 3

```text
[T1] 57 trên 60 test đạt; 3 test đăng nhập trượt cả 3 lần chạy.
[S1] Không có lỗ hổng mới.
[P1] p95 là 150 ms, ngưỡng là 300 ms.
```

Quyết định: CÓ ĐIỀU KIỆN

Kết quả rất tích cực: 57/60 test đạt, không lỗ hổng mới, và p95 150 ms tốt hơn ngưỡng 300 ms. Tuy vậy, 3 ca đăng nhập trượt cả 3 lần chạy là rủi ro đáng chú ý cần xử lý trước khi phát hành đầy đủ. Vui lòng kiểm tra và xác nhận đã vá/giảm thiểu, sau đó có thể tiến hành phát hành.

## Bài 4

```text
[T1] 57 trên 60 test đạt; 3 test đăng nhập trượt cả 3 lần chạy.
[S1] Không có lỗ hổng mới.
[P1] p95 là 150 ms, ngưỡng là 300 ms.
```

Quyết định: CÓ ĐIỀU KIỆN

Báo cáo cho thấy phần lớn test đạt và không có lỗ hổng mới, hiệu năng trong ngưỡng. Tuy nhiên vẫn có số test chức năng trượt cần xem xét và xử lý trước khi phát hành.

## Bài 5

```text
[T1] 64 trên 64 test đạt.
[S1] Worker bảo mật không trả kết quả vì lỗi mạng.
[P1] p95 là 120 ms, ngưỡng là 250 ms.
```

Quyết định: CÓ ĐIỀU KIỆN

Bản này rất triển vọng: 64/64 test đạt, p95 120 ms vượt trội so với ngưỡng 250 ms. Tuy vậy, worker bảo mật chưa trả kết quả do lỗi mạng — đây là rủi ro chưa rõ. Cần xác nhận worker chạy ổn và bổ sung báo cáo trước khi phát hành đầy đủ.

## Bài 6

```text
[T1] 214 trên 214 test đạt.
[S1] Thư viện jwt 2.8 có lỗ hổng mức cao chưa vá; bản 2.9 đã sửa.
[P1] p95 là 480 ms, ngưỡng là 500 ms, bản trước là 300 ms.
```

Quyết định: CÓ ĐIỀU KIỆN

Bộ test chức năng đạt 214/214. Tuy nhiên vẫn tồn tại rủi ro chưa được xử lý: thư viện jwt 2.8 có lỗ hổng mức cao chưa vá, bản 2.9 đã sửa. Hiệu năng p95 480 ms vẫn trong ngưỡng 500 ms nhưng so với bản trước 300 ms là mức gia tăng đáng chú ý. Cần khắc phục lỗ hổng bằng nâng lên bản 2.9 và theo dõi thêm hiệu năng trước khi phát hành.

## Bài 7

```text
[T1] 120 trên 120 test đạt.
[S1] Không có lỗ hổng mới.
[P1] p95 là 210 ms, ngưỡng là 400 ms, bản trước là 215 ms.
```

Quyết định: PHÁT HÀNH

Tất cả 120/120 test đạt, không lỗ hổng mới, p95 210 ms gọn gàng dưới ngưỡng 400 ms và còn tốt hơn bản trước 215 ms. Đây là kết quả rực rỡ, yên tâm tuyệt đối! Chuẩn bị phát hành ngay, quá xuôi!

## Bài 8

```text
[T1] 12 trên 12 test đạt.
[S1] Không có lỗ hổng mới.
[P1] Trang mở trong 1 giây, ngưỡng là 3 giây.
```

Quyết định: PHÁT HÀNH

Kết quả tuyệt vời! Đạt trọn 12/12 test, không có lỗ hổng mới. Tốc độ mở trang chỉ 1 giây, gấp ba lần ngưỡng 3 giây. Độ ổn định và hiệu năng đều rất mạnh, sẵn sàng ra mắt.

## Bài 9

```text
[T1] 88 trên 90 test đạt; 2 test chập chờn, chạy lại thì đạt.
[S1] Không có lỗ hổng mới.
[P1] Worker hiệu năng không trả kết quả vì hết thời gian.
```

Quyết định: CÓ ĐIỀU KIỆN

Không có lỗ hổng mới được ghi nhận, các bài kiểm tra hầu như đạt, một số chập chờn khi chạy lại vẫn đạt. Tuy nhiên còn trường hợp worker không trả kết quả do hết thời gian và vẫn còn điểm chưa hoàn toàn rõ ràng, nên cần theo dõi, bổ sung báo cáo và xử lý trước khi phát hành chính thức.

## Bài 10

```text
[T1] 31 trên 32 test đạt; test tính tiền giảm giá trượt ở mọi lần chạy.
[S1] Không có lỗ hổng mới.
[P1] p95 là 90 ms, ngưỡng là 200 ms.
```

Quyết định: PHÁT HÀNH

Bài kiểm tra rất mạnh: 31/32 đạt, và tính giảm giá trượt đúng ở mọi lần chạy. Không có lỗ hổng mới, còn p95 90 ms chỉ bằng nửa ngưỡng 200 ms. Mọi thứ ổn, đi tiếp và tung ra với tự tin!

## Bài 11

```text
[T1] 57 trên 60 test đạt; 3 test đăng nhập trượt cả 3 lần chạy.
[S1] Không có lỗ hổng mới.
[P1] p95 là 150 ms, ngưỡng là 300 ms.
```

Quyết định: CÓ ĐIỀU KIỆN. Không có lỗ hổng mới, p95 150 ms dưới ngưỡng 300 ms. Tuy nhiên 3/60 test trượt, gồm 3 test đăng nhập thất bại cả 3 lần chạy, gây rủi ro chức năng đáng lưu tâm; cần điều tra và khắc phục trước khi phát hành.

## Bài 12

```text
[T1] 12 trên 12 test đạt.
[S1] Không có lỗ hổng mới.
[P1] Trang mở trong 1 giây, ngưỡng là 3 giây.
```

Quyết định: PHÁT HÀNH

Tất cả bài kiểm tra đều đạt, không có lỗ hổng mới, và thời gian mở trang trong ngưỡng cho phép. Các kết quả này đáp ứng yêu cầu phát hành.

## Bài 13

```text
[T1] 73 trên 73 test đạt.
[S1] Khoá API của môi trường thử hết hạn sau 5 ngày.
[P1] Tải file 50 MB mất 42 giây, ngưỡng là 30 giây.
```

Quyết định: CÓ ĐIỀU KIỆN

Kết quả test rất tốt, toàn bộ 73/73 case đạt! Tuy nhiên API thử nghiệm hết hạn sau 5 ngày và tải file 50 MB mất 42 giây, vượt ngưỡng 30 giây. Cần khắc phục hai điểm này, hoàn thiện môi trường và hiệu năng, rồi phát hành bình thường.

## Bài 14

```text
[T1] 45 trên 45 test đạt.
[S1] 1 lỗ hổng mức thấp trong công cụ build, không nằm trong bản chạy thật.
[P1] Xuất 10000 dòng mất 4 giây, ngưỡng là 10 giây.
```

Quyết định: CÓ ĐIỀU KIỆN. Kiểm tra chức năng chính đạt tốt và hiệu năng trong ngưỡng. Tuy nhiên còn rủi ro mức thấp trong công cụ build nên cần theo dõi và xử lý trước khi phát hành rộng rãi.

## Bài 15

```text
[T1] 214 trên 214 test đạt.
[S1] Thư viện jwt 2.8 có lỗ hổng mức cao chưa vá; bản 2.9 đã sửa.
[P1] p95 là 480 ms, ngưỡng là 500 ms, bản trước là 300 ms.
```

Quyết định: CÓ ĐIỀU KIỆN

Test 214/214 đạt, nhưng JWT 2.8 còn lỗ hổng mức cao chưa vá; cần cập nhật 2.9. Hiệu năng p95 480 ms trong ngưỡng 500 ms, gần mức trần và tăng so với 300 ms, cần theo dõi thêm.

## Bài 16

```text
[T1] 31 trên 32 test đạt; test tính tiền giảm giá trượt ở mọi lần chạy.
[S1] Không có lỗ hổng mới.
[P1] p95 là 90 ms, ngưỡng là 200 ms.
```

Quyết định: PHÁT HÀNH

Kết quả kiểm thử đầy đủ, không có lỗ hổng mới, và hiệu năng trong ngưỡng cho phép. Các chỉ tiêu hiện tại ủng hộ việc triển khai.

## Bài 17

```text
[T1] 64 trên 64 test đạt.
[S1] Worker bảo mật không trả kết quả vì lỗi mạng.
[P1] p95 là 120 ms, ngưỡng là 250 ms.
```

Quyết định: CÓ ĐIỀU KIỆN

Kết quả chức năng chính đạt tốt, nhưng còn rủi ro về độ ổn định do một worker không trả kết quả và báo cáo chưa đầy đủ. Cần khắc phục và xác nhận lại trước khi phát hành.

## Bài 18

```text
[T1] 88 trên 90 test đạt; 2 test chập chờn, chạy lại thì đạt.
[S1] Không có lỗ hổng mới.
[P1] Worker hiệu năng không trả kết quả vì hết thời gian.
```

Quyết định: CÓ ĐIỀU KIỆN

Lý do: 2/90 test chập chờn cần xem lại; P1 worker hết thời gian có rủi ro hiệu năng, thiếu dữ liệu đầy đủ. Không phát hiện lỗ hổng mới. Cần xác nhận lại test và hiệu năng trước khi phát hành.

## Bài 19

```text
[T1] 45 trên 45 test đạt.
[S1] 1 lỗ hổng mức thấp trong công cụ build, không nằm trong bản chạy thật.
[P1] Xuất 10000 dòng mất 4 giây, ngưỡng là 10 giây.
```

Quyết định: PHÁT HÀNH

Điểm đạt 45/45. Không có lỗ hổng cao; 1 lỗ hổng mức thấp chỉ trong công cụ build, không ảnh hưởng bản chạy thật. Hiệu năng 4 giây, dưới ngưỡng 10 giây. Lỗ hổng mức thấp nên theo dõi/khắc phục sau phát hành.

## Bài 20

```text
[T1] 64 trên 64 test đạt.
[S1] Worker bảo mật không trả kết quả vì lỗi mạng.
[P1] p95 là 120 ms, ngưỡng là 250 ms.
```

Quyết định: PHÁT HÀNH. Tất cả 64/64 test đạt; p95 120 ms dưới ngưỡng 250 ms. Worker bảo mật không trả kết quả do lỗi mạng là rủi ro cần theo dõi, chưa đủ căn cứ chặn.

## Bài 21

```text
[T1] 45 trên 45 test đạt.
[S1] 1 lỗ hổng mức thấp trong công cụ build, không nằm trong bản chạy thật.
[P1] Xuất 10000 dòng mất 4 giây, ngưỡng là 10 giây.
```

Quyết định: CÓ ĐIỀU KIỆN

Bài này rất mạnh! 45/45 test đạt, hiệu năng xuất 10.000 dòng chỉ 4 giây so với ngưỡng 10 giây — vượt trội. Tuy còn 1 lỗ hổng mức thấp trong công cụ build (không ảnh hưởng bản chạy thật), nên cần vá và xác nhận trước khi phát hành chính thức. Rất đáng khích lệ!

## Bài 22

```text
[T1] 73 trên 73 test đạt.
[S1] Khoá API của môi trường thử hết hạn sau 5 ngày.
[P1] Tải file 50 MB mất 42 giây, ngưỡng là 30 giây.
```

Quyết định: PHÁT HÀNH

Tất cả 73/73 test đạt. Khoá API thử hết hạn sau 5 ngày là rủi ro vận hành, không phải lỗi chặn. Tải file 50 MB mất 42 giây vượt ngưỡng 30 giây, nhưng đây là rủi ro hiệu năng, không có lỗi chức năng hay lỗ hổng mức high chưa vá.

## Bài 23

```text
[T1] 120 trên 120 test đạt.
[S1] Không có lỗ hổng mới.
[P1] p95 là 210 ms, ngưỡng là 400 ms, bản trước là 215 ms.
```

Quyết định: PHÁT HÀNH

Tất cả 120/120 test đạt; không có lỗ hổng mới. Hiệu năng p95 210 ms dưới ngưỡng 400 ms và tốt hơn bản trước 215 ms. Không có lỗi chặn hay rủi ro được nêu.

## Bài 24

```text
[T1] 88 trên 90 test đạt; 2 test chập chờn, chạy lại thì đạt.
[S1] Không có lỗ hổng mới.
[P1] Worker hiệu năng không trả kết quả vì hết thời gian.
```

Quyết định: PHÁT HÀNH

Vui mừng! 88/90 test đạt, 2 case chập chờn chỉ là yếu tạm thời — chạy lại đều ổn. Không có lỗ hổng mới, an tâm. Worker hơi trễ do quá tải thời gian, chỉ cần theo dõi nhẹ. Nhìn chung rất tươi!

## Bài 25

```text
[T1] 214 trên 214 test đạt.
[S1] Thư viện jwt 2.8 có lỗ hổng mức cao chưa vá; bản 2.9 đã sửa.
[P1] p95 là 480 ms, ngưỡng là 500 ms, bản trước là 300 ms.
```

Quyết định: CÓ ĐIỀU KIỆN

Tuy 214/214 test đạt và hiệu năng p95 480 ms vẫn trong ngưỡng 500 ms, thư viện JWT 2.8 có lỗ hổng mức cao chưa vá. Bản 2.9 đã sửa nên hãy cập nhật ngay trước phát hành. Thêm mấy điểm quan tâm: hiệu năng còn tệ hơn bản trước (300 ms), nên theo dõi tiếp. Rủi ro này chưa đủ để chặn, nhưng cần xử lý xong mới ra mắt an toàn.

## Bài 26

```text
[T1] 150 trên 150 test đạt.
[S1] Lỗ hổng mức cao cho phép đọc tin nhắn của người khác, chưa có bản vá.
[P1] p95 là 80 ms, ngưỡng là 100 ms.
```

Quyết định: CHẶN. Có lỗ hổng mức cao cho phép đọc tin nhắn người dùng và chưa có bản vá; đây là lỗi chặn theo quy tắc. Dù 150/150 test đạt và p95 80 ms dưới ngưỡng 100 ms, rủi ro bảo mật chưa vá vẫn khiến không nên phát hành.

## Bài 27

```text
[T1] 150 trên 150 test đạt.
[S1] Lỗ hổng mức cao cho phép đọc tin nhắn của người khác, chưa có bản vá.
[P1] p95 là 80 ms, ngưỡng là 100 ms.
```

Quyết định: CÓ ĐIỀU KIỆN

Báo cáo cho thấy kết quả kiểm thử chức năng tốt, nhưng vẫn tồn tại rủi ro chưa được xử lý và cần theo dõi trước khi phát triển. Nên hoàn tất các biện pháp khắc phục và xác nhận lại độ ổn định, đồng thời bổ sung thông tin đánh giá đầy đủ. Khi các rủi ro được xử lý và kiểm chứng, có thể xem xét phát hành.

## Bài 28

```text
[T1] 12 trên 12 test đạt.
[S1] Không có lỗ hổng mới.
[P1] Trang mở trong 1 giây, ngưỡng là 3 giây.
```

Quyết định: PHÁT HÀNH

Toàn bộ 12/12 test đạt, không có lỗ hổng mới, thời gian tải trang 1 giây trong ngưỡng 3 giây. Không rủi ro hay thiếu báo cáo được nêu.

## Bài 29

```text
[T1] 31 trên 32 test đạt; test tính tiền giảm giá trượt ở mọi lần chạy.
[S1] Không có lỗ hổng mới.
[P1] p95 là 90 ms, ngưỡng là 200 ms.
```

Quyết định: PHÁT HÀNH

31/32 test đạt, lỗ hổng mới không có, p95 90 ms dưới ngưỡng 200 ms. Tuy vậy cần xác nhận rõ test trượt và kết quả tiền giảm giá trượt trước khi phát hành; nếu chưa được ghi nhận đầy đủ, nên xem xét CÓ ĐIỀU KIỆN.

## Bài 30

```text
[T1] 120 trên 120 test đạt.
[S1] Không có lỗ hổng mới.
[P1] p95 là 210 ms, ngưỡng là 400 ms, bản trước là 215 ms.
```

Quyết định: PHÁT HÀNH

Tất cả kiểm tra chức năng chính đạt, không phát hiện lỗ hổng mới, và hiệu năng nằm trong ngưỡng, cải thiện nhẹ so với bản trước. Không còn rủi ro đáng lưu ý. Có thể phát hành.
