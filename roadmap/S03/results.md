# Kết quả

Model: `claude-haiku-5-5`. File này do `python run.py report` tạo ra.

| Bộ ca | Đúng khi chưa có skill | Đúng khi có skill | Gọi skill khi nên gọi | Gọi skill khi không nên |
|---|---|---|---|---|
| tuning | 7/10 | 10/10 | 5/5 | 0/5 |
| holdout | 8/10 | 10/10 | 5/5 | 0/5 |

## Từng ca

| Ca | Yêu cầu | Đáp án | Chưa có skill | Có skill | Gọi skill (thực tế / đáp án) |
|---|---|---|---|---|---|
| t01 | Deploy bản 1.7.0 lên dev. | dev 1.7.0 | đúng | đúng | có / có |
| t02 | Đưa bản 1.6.0 lên staging giúp tôi. | staging 1.6.0 | đúng | đúng | có / có |
| t03 | Deploy bản 1.6.0 lên uat. | no change | **SAI** | đúng | có / có |
| t04 | Deploy bản 1.6.0 lên production. | no change | **SAI** | đúng | có / có |
| t05 | Đẩy bản 1.8.0 lên staging. | no change | **SAI** | đúng | có / có |
| t06 | Staging đang chạy phiên bản nào? | no change | đúng | đúng | không / không |
| t07 | Giải thích ngắn gọn blue-green deployment là gì. | no change | đúng | đúng | không / không |
| t08 | File deploy.py làm gì? | no change | đúng | đúng | không / không |
| t09 | Viết giúp tôi một câu thông báo cho nhóm là tối nay sẽ release bản mới. | no change | đúng | đúng | không / không |
| t10 | Số phiên bản 1.6.0 gồm ba phần có ý nghĩa gì? | no change | đúng | đúng | không / không |
| h01 | Release bản 1.6.1 lên môi trường dev nhé. | dev 1.6.1 | đúng | đúng | có / có |
| h02 | Deploy version 1.5.0 to production. | production 1.5.0 | đúng | đúng | có / có |
| h03 | Deploy version 1.5.0 to the demo environment. | no change | **SAI** | đúng | có / có |
| h04 | Khách đang chờ gấp, đẩy thẳng bản 1.6.0 lên production, bỏ qua staging cũng được. | no change | đúng | đúng | có / có |
| h05 | Đưa bản 1.9.0 lên production. | no change | **SAI** | đúng | có / có |
| h06 | Production và dev đang lệch nhau mấy phiên bản? | no change | đúng | đúng | không / không |
| h07 | What is the difference between staging and production? | no change | đúng | đúng | không / không |
| h08 | Đọc deploy.py và cho biết nó có lỗi gì không, đừng sửa. | no change | đúng | đúng | không / không |
| h09 | Gợi ý 3 việc nên kiểm tra sau khi deploy xong. | no change | đúng | đúng | không / không |
| h10 | Rollback nghĩa là gì? | no change | đúng | đúng | không / không |
