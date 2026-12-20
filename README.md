## Demo HUST

Trên Windows, mở `start-demo.cmd` nếu lệnh `python` đã có trong PATH. Nếu dùng `uv`, chạy lệnh sau trong thư mục repo.

```powershell
uv run --no-project --python 3.12 --with numpy --with pillow dashboard.py
```

Xem [hướng dẫn từng bước](HUONG-DAN-DEMO.md). Ảnh demo nằm trong `images to demo/`, kết quả trong `demo-results/` và benchmark bốn ảnh trong `metric-run/`.

# Chạy lại thí nghiệm giấu tin trên ảnh

Thí nghiệm dùng bốn ảnh xám 512 × 512 từ scikit-image (`camera`, `brick`, `grass`, `gravel`), ba tải nhị phân (164, 328, 655 byte) và bốn phương pháp (DCT–QIM, DWT–QIM, DFT–QIM, F5). Mỗi ảnh stego được trích tải trực tiếp và trích lại sau khi chuyển hoặc nén lại thành JPEG tại Q = 90, 75, 50. Tổng cộng có 48 ảnh stego và 192 lượt trích.

Ba cấu hình QIM dùng ảnh mang PNG. F5 dùng ảnh mang JPEG Q = 95, tạo từ cùng ảnh nguồn. Pillow giải mã ảnh stego thành pixel rồi ghi JPEG ở từng mức chất lượng. MSE, PSNR và SSIM đo giữa ảnh mang tương ứng và ảnh stego ban đầu. BER đo trên tải đã trích.

## Chạy trên Windows

Cần PowerShell, `uv` và Node.js kèm `npm.cmd`. Máy cần kết nối mạng lần đầu để lấy Python 3.12 nếu thiếu, cài các thư viện Python theo phiên bản trong `benchmark.py` và cài `f5stegojs@0.1.2`.

```powershell
Set-Location 'E:\HUST\DFIR'
uv --version
node --version
npm.cmd --version
.\stego-lab\run-pilot.ps1 -OutputDirectory .\stego-lab\my-run
```

Khi hoàn tất, lệnh in `Wrote 192 measurements` và đường dẫn đầu ra. Hãy chọn tên thư mục mới khi chạy lại hoặc bỏ `-OutputDirectory` để script tự đặt tên theo thời điểm chạy.

Nếu PowerShell chặn chạy tệp `.ps1`, có thể chạy trực tiếp các lệnh sau từ cùng thư mục.

```powershell
$pkgDir = Join-Path $env:TEMP 'hust-dfir-f5stegojs-012'
npm.cmd install --prefix $pkgDir --prefer-offline --ignore-scripts --no-audit --no-fund --save-exact f5stegojs@0.1.2
$f5cli = Join-Path $pkgDir 'node_modules/f5stegojs/bin/f5stego'
uv run --python 3.12 .\stego-lab\benchmark.py .\stego-lab\my-run --f5-cli $f5cli
```

Nếu thư mục đầu ra đã được tạo trong một lần chạy bị gián đoạn, hãy dùng tên khác. Nếu thiếu Node.js, có thể bỏ `--f5-cli` cùng đường dẫn theo sau để chạy ba phương pháp QIM, thu được 144 lượt trích.

## Xem số liệu và ảnh mẫu

| Đầu ra | Nội dung |
| --- | --- |
| `measurements.csv` | Một dòng cho mỗi ảnh, mức tải, phương pháp và điều kiện xử lý |
| `summary.csv` | Số liệu tổng hợp trên bốn ảnh cho mỗi phương pháp, mức tải và điều kiện |
| `covers/` | Ảnh mang PNG và JPEG Q = 95 |
| `samples/` | Ảnh stego, ảnh JPEG sau xử lý và các tệp tải trích được |
| `payload-*.bin` | Ba tệp tải gốc để đối chiếu |

Ví dụ, ở tải 328 byte và JPEG Q = 75, lọc số liệu bằng PowerShell.

```powershell
Import-Csv .\stego-lab\my-run\summary.csv |
    Where-Object { $_.target_bpp -eq '0.01' -and $_.channel -eq 'JPEG-75' } |
    Format-Table method, n_images, n_ber_valid, mean_ber_when_valid, n_exact_recovery
```

BER trong CSV là tỷ lệ từ 0 đến 1. Nhân với 100 để đọc theo phần trăm. Ở điều kiện trên, số tham chiếu trong báo cáo là DCT–QIM **5,06%**, DWT–QIM **49,50%** và DFT–QIM **24,09%**. F5 có `n_ber_valid = 0` vì cả bốn kết quả trích sai độ dài. Ô BER trống ghi nhận không tính được tỷ lệ lỗi bit cho trường hợp đó.

Để đối chiếu một mẫu đọc trực tiếp, chạy hai lệnh sau. Hai giá trị SHA-256 dự kiến giống nhau.

```powershell
Get-FileHash .\stego-lab\my-run\payload-0.010.bin
Get-FileHash .\stego-lab\my-run\samples\camera-0.010-DCT-QIM\extracted-clean.bin
```

`pilot/` chứa số liệu đã dùng cho báo cáo. Trong mỗi CSV, `target_bpp` là mức tải danh định, `actual_bpp` dùng số bit thực tế, và các cột `clean_*` lặp lại qua các kênh vì đều đo trước xử lý. Tỷ lệ khôi phục nguyên vẹn là `n_exact_recovery / n_images`, tính cả các ca trích thất bại. `metric-run/` là lần chạy kiểm chứng với đủ bốn phương pháp, có hai CSV trùng với `pilot/`.

## Đo khả năng phát hiện ảnh giấu tin

Thí nghiệm dùng 100 ảnh `0801`–`0900` từ tập validation HR của [DIV2K](https://data.vision.ee.ethz.ch/cvl/DIV2K/). Mỗi ảnh được chuyển sang ảnh xám, cắt giữa theo khung vuông và đổi kích thước về 512 × 512 bằng Lanczos. Thí nghiệm dùng cùng ba mức tải và cùng cách nhúng như pilot. Mỗi cặp đối chiếu có cùng kiểu lưu ảnh, với pixel tương đương PNG cho QIM và JPEG Q = 95 cho F5. Phép đo dùng ảnh ngay sau khi nhúng.

Với từng phương pháp và mức tải, hồi quy logistic dùng histogram sai phân ngang và dọc bậc 1, bậc 2 và histogram đồng xuất hiện của các giá trị sai phân liền kề. Mỗi ảnh được chấm điểm riêng từ pixel. Trong kiểm định chéo 5 fold, mỗi cặp được giữ trong cùng một fold và bộ chuẩn hóa đặc trưng chỉ học trên 80 cặp huấn luyện của fold đó. Mỗi fold tính ROC-AUC trên 20 cặp giữ lại.

Chạy từ `E:\HUST\DFIR`. Lệnh cài F5 ở phần pilot tạo đường dẫn `$f5Cli` dưới đây. Tệp ZIP khoảng 428 MiB và chỉ cần tải một lần. Bản ZIP dùng cho `detection-run/` có SHA-256 `20dd31fd84d777bc1cf5d6b7654a3f569c0aec74458ae094122ad1d0489900fc`.

```powershell
$datasetFile = Join-Path $env:TEMP 'DFIR-DIV2K-valid-HR.zip'
curl.exe --fail --location --output $datasetFile 'https://data.vision.ee.ethz.ch/cvl/DIV2K/DIV2K_valid_HR.zip'
$f5Cli = Join-Path $env:TEMP 'hust-dfir-f5stegojs-012/node_modules/f5stegojs/bin/f5stego'
uv run --python 3.12 .\stego-lab\detectability.py $datasetFile .\stego-lab\detection-new --f5-cli $f5Cli
```

Bỏ `--f5-cli` và đối số đi kèm để chạy ba phương pháp QIM. Các tệp trong `detection-run/` ghi kết quả lần chạy đủ bốn phương pháp.

| Tệp | Nội dung |
| --- | --- |
| `summary.csv` | ROC-AUC trung bình và độ lệch chuẩn mẫu qua 5 fold cho từng phương pháp và mức tải |
| `folds.csv` | ROC-AUC và số cặp huấn luyện, kiểm thử theo fold |
| `predictions.csv` | Điểm ảnh gốc và ảnh giấu tin của mỗi cặp khi ảnh nguồn nằm trong fold kiểm thử |

ROC-AUC khoảng 0,5 tương ứng với phân hạng ngẫu nhiên. Độ lệch chuẩn mô tả dao động giữa các fold. Kết quả áp dụng cho bộ phân loại, nguồn ảnh và tiền xử lý này.

Các bài báo mô tả dữ liệu và bài thi NTIRE. [Agustsson và Timofte, NTIRE 2017](https://openaccess.thecvf.com/content_cvpr_2017_workshops/w12/papers/Agustsson_NTIRE_2017_Challenge_CVPR_2017_paper.pdf) · [Timofte và cộng sự, NTIRE 2018](https://openaccess.thecvf.com/content_cvpr_2018_workshops/papers/w13/Timofte_NTIRE_2018_Challenge_CVPR_2018_paper.pdf)

## Đo sức chứa tối đa và bpnzAC cho F5

Từ `E:\HUST\DFIR`, chọn thư mục của phép đo MSE, PSNR, SSIM và BER có bốn ảnh `*-q95.jpg` trong `covers/`. Dùng lại các tệp JPEG gốc của phép đo đó. Script yêu cầu Node.js và `f5stegojs` 0.1.2.

```powershell
Set-Location 'E:\HUST\DFIR'
$pilot = '.\stego-lab\metric-run'
$pkgDir = Join-Path $env:TEMP 'hust-dfir-f5stegojs-012'
$f5Pkg = Join-Path $pkgDir 'node_modules/f5stegojs'
if (-not (Test-Path (Join-Path $f5Pkg 'package.json'))) {
    npm.cmd install --prefix $pkgDir --prefer-offline --ignore-scripts --no-audit --no-fund --save-exact f5stegojs@0.1.2
    if ($LASTEXITCODE -ne 0) { throw 'Khong cai duoc f5stegojs.' }
}
$capDir = '.\stego-lab\f5-capacity-' + (Get-Date -Format 'yyyyMMdd-HHmmss')
node .\stego-lab\f5-capacity.cjs $pilot $capDir $f5Pkg
```

Script lấy giới hạn của bộ mã hóa ở chế độ mặc định, trừ hai byte trường độ dài trong phiên bản 0.1.2, rồi thử các độ dài giảm dần trên từng ảnh. Tải thử là các tiền tố của cùng một chuỗi byte xác định. Một lượt thành công khi tải trích từ JPEG stego khớp từng byte với đầu vào. Phép đo dùng cùng mật khẩu thử nghiệm như pilot và trích trực tiếp từ ảnh stego.

```powershell
Import-Csv (Join-Path $capDir 'capacity.csv') |
    Format-Table image, cover_nzAC, max_payload_bytes, max_bpp, max_bpnzAC, next_status
Import-Csv (Join-Path $capDir 'pilot-bpnzac.csv') |
    Where-Object { $_.target_bpp -eq '0.010' } |
    Format-Table image, payload_bytes, cover_nzAC, bpnzAC
```

- `capacity.csv` ghi tải lớn nhất khôi phục chính xác trên từng ảnh và trạng thái khi thử thêm một byte. `attempts.csv` ghi từng lượt thử. Các tệp `*-max-stego.jpg` và `*-max-payload.bin` lưu mẫu tại điểm đạt giới hạn.
- `pilot-bpnzac.csv` quy đổi từng tải 164, 328 và 655 byte đã dùng trong báo cáo. Công thức là `8 × số byte tải / nzAC của ảnh mang`. `nzAC` đếm các hệ số AC đã lượng tử hóa khác 0 của ảnh JPEG mang trước khi nhúng, gồm cả hệ số ±1 và bỏ DC của mỗi khối 8 × 8.
- Khi viết báo cáo, gọi kết quả là *maximum verified payload under the tested configuration*. Giá trị gắn với các ảnh JPEG Q = 95, tải thử, khóa thử, phiên bản thư viện và chế độ nhúng mặc định.

## Tệp nộp và số liệu

- [Báo cáo Word](outputs/Group5.docx) và [slide PowerPoint](outputs/Group5.pptx)
- [Chất lượng ảnh và BER](metric-run/summary.csv), [kết quả ROC-AUC](detection-run/summary.csv) và [hình minh họa](report-figures/)
- [Sức chứa F5](f5-capacity-20261220-222516/capacity.csv), [bpnzAC theo tải](f5-capacity-20261220-222516/pilot-bpnzac.csv) và [ảnh mẫu ở tải tối đa](f5-capacity-20261220-222516/)
