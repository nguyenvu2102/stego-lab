import csv
from pathlib import Path
import sys

from docx import Document
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor


base = Path(__file__).resolve().parent
with (base / "pilot/summary.csv").open(encoding="utf-8") as file:
    summary = list(csv.DictReader(file))
with (base / "pilot/measurements.csv").open(encoding="utf-8") as file:
    measurements = list(csv.DictReader(file))

doc = Document()
doc.core_properties.title = "Giấu tin trong ảnh số trên miền biến đổi"
doc.core_properties.subject = "Báo cáo học phần về DCT, DWT, DFT và thử nghiệm"
section = doc.sections[0]
section.page_width, section.page_height = Cm(21), Cm(29.7)
section.left_margin, section.right_margin = Cm(2.55), Cm(2.55)
section.top_margin, section.bottom_margin = Cm(2.3), Cm(2.3)
section.different_first_page_header_footer = True

for name, size in [("Normal", 12), ("Title", 24), ("Subtitle", 14),
                   ("Heading 1", 16), ("Heading 2", 13), ("Caption", 11),
                   ("Footer", 10), ("List Bullet", 12)]:
    style = doc.styles[name]
    style.font.name = "Times New Roman"
    style.font.size = Pt(size)
    style.font.color.rgb = RGBColor.from_string("000000")
    for attr in ("asciiTheme", "hAnsiTheme", "eastAsiaTheme", "cstheme"):
        style.element.get_or_add_rPr().rFonts.attrib.pop(qn("w:" + attr), None)
    lang = OxmlElement("w:lang")
    lang.set(qn("w:val"), "vi-VN")
    style.element.get_or_add_rPr().append(lang)

normal = doc.styles["Normal"].paragraph_format
normal.line_spacing = 1.12
normal.space_after = Pt(7)
for name in ("Heading 1", "Heading 2"):
    style = doc.styles[name]
    style.font.bold = True
    style.paragraph_format.space_before = Pt(10)
    style.paragraph_format.space_after = Pt(5)
    style.paragraph_format.keep_with_next = True
title_style = doc.styles["Title"]
title_style.font.bold = True
for border in title_style.element.xpath("./w:pPr/w:pBdr/w:bottom"):
    border.set(qn("w:val"), "nil")
tbl_style = doc.styles.add_style("Data cell", WD_STYLE_TYPE.PARAGRAPH)
tbl_style.base_style = doc.styles["Normal"]
tbl_style.font.size = Pt(10.5)
tbl_style.paragraph_format.line_spacing = 1.04
tbl_style.paragraph_format.space_after = Pt(3)
tbl_style.paragraph_format.space_before = Pt(3)
foot = section.footer.paragraphs[0]
foot.alignment = WD_ALIGN_PARAGRAPH.CENTER
field = OxmlElement("w:fldSimple")
field.set(qn("w:instr"), "PAGE")
foot._p.append(field)


def p(text, style=None):
    follows_table = doc.element.body[-2].tag == qn("w:tbl") if len(doc.element.body) >= 2 else False
    paragraph = doc.add_paragraph(text, style=style)
    if follows_table:
        paragraph.paragraph_format.space_before = Pt(6)
    return paragraph


def h(text, level=1):
    doc.add_heading(text, level)


def center(text, style=None, before=0, after=0):
    paragraph = p(text, style)
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.space_before = Pt(before)
    paragraph.paragraph_format.space_after = Pt(after)


def caption(text):
    paragraph = p(text, "Caption")
    paragraph.paragraph_format.keep_with_next = True


def table(headers, rows, widths, numeric=()):
    widget = doc.add_table(rows=1, cols=len(headers))
    widget.style = "Table Grid"
    widget.autofit = False
    for col, width in zip(widget.columns, widths):
        col.width = Cm(width)
    for idx, cells in enumerate([headers, *rows]):
        row = widget.rows[0] if idx == 0 else widget.add_row()
        props = row._tr.get_or_add_trPr()
        props.append(OxmlElement("w:cantSplit"))
        if idx == 0:
            props.append(OxmlElement("w:tblHeader"))
        for j, value in enumerate(cells):
            cell = row.cells[j]
            cell.width = Cm(widths[j])
            para = cell.paragraphs[0]
            para.style = "Data cell"
            para.alignment = WD_ALIGN_PARAGRAPH.RIGHT if j in numeric else WD_ALIGN_PARAGRAPH.LEFT
            run = para.add_run(str(value))
            if idx == 0:
                run.bold = True
                para.paragraph_format.keep_with_next = True
            if idx == 0 or idx % 2 == 0:
                fill = OxmlElement("w:shd")
                fill.set(qn("w:fill"), "E3EAF1" if idx == 0 else "F5F7F9")
                cell._tc.get_or_add_tcPr().append(fill)


def link(paragraph, label, url):
    from docx.opc.constants import RELATIONSHIP_TYPE

    hyperlink = OxmlElement("w:hyperlink")
    hyperlink.set(qn("r:id"), paragraph.part.relate_to(url, RELATIONSHIP_TYPE.HYPERLINK, is_external=True))
    run = OxmlElement("w:r")
    props = OxmlElement("w:rPr")
    color = OxmlElement("w:color")
    color.set(qn("w:val"), "234C75")
    props.append(color)
    run.append(props)
    text = OxmlElement("w:t")
    text.text = label
    run.append(text)
    hyperlink.append(run)
    paragraph._p.append(hyperlink)


def ref(index, citation, links=()):
    item = p(f"[{index}] {citation}")
    item.paragraph_format.left_indent = Cm(0.65)
    item.paragraph_format.first_line_indent = Cm(-0.65)
    item.paragraph_format.space_after = Pt(5)
    item.paragraph_format.keep_together = True
    for label, url in links:
        item.add_run("  ")
        link(item, label, url)


center("BÁO CÁO HỌC PHẦN", before=43, after=15)
center("GIẤU TIN TRONG ẢNH SỐ\nTRÊN MIỀN BIẾN ĐỔI", "Title", after=12)
center("Cơ sở lý thuyết và thử nghiệm với DCT, DWT, DFT", "Subtitle", after=36)
center("Học phần  ........................................................................", after=9)
center("Giảng viên  ......................................................................", after=9)
center("Nhóm thực hiện  ..............................................................", after=9)
center("Thành viên và MSSV  .....................................................", after=26)
h("Tóm tắt")
p("Báo cáo trình bày mô hình giấu tin trong ảnh số, vị trí nhúng trên ba miền biến đổi DCT, DWT và DFT, cùng cách đánh giá độ trung thực, mức tải, khả năng khôi phục, độ bền và khả năng bị phát hiện. Thử nghiệm thăm dò sử dụng bốn ảnh xám 512 × 512, ba mức tải và bốn phương pháp gồm DCT–QIM, DWT–QIM, DFT–QIM và F5. Cả 48 ảnh stego cho phép khôi phục chính xác dữ liệu khi đọc trực tiếp. Sau khi lưu thành JPEG ở mức chất lượng Q = 75, tại mức tải xấp xỉ 0,01 bit/pixel, tỷ lệ lỗi bit trung bình của ba cấu hình QIM lần lượt là 5,06%, 49,50% và 24,09%. F5 trả dữ liệu sai độ dài trong cả bốn mẫu ở điều kiện này. Kết quả mô tả các cấu hình đã đo. Khả năng bị phát hiện được trình bày dưới dạng kế hoạch đánh giá.")
p("Từ khóa  Giấu tin ảnh số, DCT, DWT, DFT, F5, QIM, steganalysis.")

doc.add_page_break()
h("1. Khái niệm và mục tiêu")
p("Giấu tin trong ảnh số (image steganography) dùng một ảnh mang để chứa dữ liệu sao cho việc có thông điệp khó bị nhận biết. Mật mã bảo vệ nội dung thông điệp, còn giấu tin hướng đến việc che giấu sự hiện diện của thông điệp. Có thể mã hóa trước khi nhúng để bảo vệ nội dung. Khả năng phát hiện vẫn phụ thuộc vào dấu vết do quá trình nhúng để lại trên ảnh [1–3].")
p("Ảnh mang (cover image) là ảnh trước khi nhúng. Tải tin (payload) là chuỗi dữ liệu cần nhúng. Ảnh stego là ảnh sau khi nhúng. Khóa K có thể dùng để chọn vị trí hoặc thứ tự nhúng. Phân tích giấu tin (steganalysis) xem xét một ảnh để quyết định ảnh có chứa thông điệp hay không.")
caption("Bảng 1. Bốn mục tiêu của thiết kế giấu tin")
table(["Mục tiêu", "Câu hỏi đánh giá"], [
    ("Độ khó nhận thấy", "Ảnh thay đổi bao nhiêu về giá trị pixel và cấu trúc thị giác?"),
    ("Sức chứa", "Có thể nhúng bao nhiêu dữ liệu trong điều kiện đã đặt?"),
    ("Tính an toàn", "Bộ phát hiện đã chọn phân biệt ảnh mang và ảnh stego ở mức nào?"),
    ("Độ bền", "Có thể khôi phục tải tin sau khi ảnh bị xử lý hay không?"),
], [4.1, 11.8])
p("Tăng tải có thể làm biến đổi nhiều hệ số hơn. Tăng cường độ chỉnh sửa có thể giúp bit chịu được một số phép xử lý, đồng thời làm ảnh sai khác nhiều hơn. Các mục tiêu vì vậy cần được đo bằng các chỉ số riêng.")
h("2. Mô hình người gửi, người nhận và bên giám sát")
p("Người gửi dùng hàm nhúng E để tạo ảnh S = E(C, M, K) từ ảnh mang C, tải M và khóa K. Kênh truyền có thể biến S thành S′ = T(S) qua thao tác nén, đổi kích thước hoặc thêm nhiễu. Người nhận dùng hàm trích G để thu M̂ = G(S′, K). Khi kênh giữ nguyên ảnh, phép thử cơ bản là đối chiếu từng bit của M̂ với M [1].")
p("Bên giám sát thụ động quan sát và phân loại ảnh. Bên giám sát chủ động có thể xử lý ảnh, chẳng hạn nén lại JPEG, làm gián đoạn quá trình trích xuất. Mô hình giả định bên giám sát biết thuật toán và khóa được giữ bí mật. Khóa điều khiển vị trí nhúng, còn dấu vết thống kê có thể tồn tại sau khi đổi khóa [1, 3].")
p("Với trích xuất mù, người nhận dùng ảnh stego và thông tin cấu hình cần thiết, chẳng hạn khóa hoặc độ dài tải. Với trích xuất có ảnh tham chiếu, người nhận còn cần ảnh mang. Các cấu hình QIM trong phép thử dùng độ dài và vị trí đã biết trước. F5 dùng mật khẩu thử và thông tin định dạng tải do công cụ xử lý.")

doc.add_page_break()
h("3. Giấu tin trên miền biến đổi")
p("Trong miền không gian, phép nhúng tác động trực tiếp lên pixel. Trong miền biến đổi, ảnh được biểu diễn bằng các hệ số, sau đó thuật toán sửa một tập hệ số và biến đổi ngược để dựng ảnh. Với phương pháp trên JPEG, công cụ có thể sửa trực tiếp hệ số DCT đã lượng tử hóa rồi ghi lại tệp JPEG [1, 2].")
h("3.1. DCT và hệ số JPEG", 2)
p("JPEG cơ sở chia ảnh thành các khối 8 × 8. Hệ số DC biểu diễn thành phần trung bình của khối, còn các hệ số AC biểu diễn sự biến thiên. Lượng tử hóa làm tròn hệ số theo bảng lượng tử. Khi JPEG được giải mã rồi mã hóa lại, hệ số có thể đổi giá trị và bit nhúng có thể mất [4].")
p("F5 chọn các hệ số AC khác 0, hoán vị thứ tự và dùng mã hóa ma trận để giảm số hệ số phải sửa. Khi cần thay đổi, F5 giảm độ lớn hệ số. Nếu độ lớn giảm về 0, phía trích sẽ bỏ qua hệ số đó và phía nhúng phải nhúng lại phần dữ liệu liên quan. Hiện tượng này gọi là shrinkage [5].")
p("QIM (Quantization Index Modulation) biểu diễn bit 0 và 1 bằng hai tập mức lượng tử. Phép nhúng đưa hệ số tới mức gần nhất thuộc tập của bit cần lưu. Phép trích đọc tập tương ứng với mức gần nhất. Tăng khoảng cách giữa các mức có thể tăng khả năng chịu sai lệch, với chi phí là biến đổi hệ số lớn hơn [7].")
h("3.2. DWT và các dải chi tiết", 2)
p("DWT hai chiều tách ảnh thành dải xấp xỉ LL và ba dải chi tiết LH, HL, HH. Có thể tiếp tục phân rã LL để phân tích nhiều mức. Nhúng vào các dải chi tiết có thể giảm ảnh hưởng lên cấu trúc lớn, trong khi lọc hoặc nén có thể xóa các biến đổi ở dải chi tiết. Điều này phụ thuộc vào ảnh, wavelet, mức phân rã và kênh xử lý [1, 2, 8]. Phép thử dùng Haar một mức và dải chi tiết chéo HH.")
h("3.3. DFT và các cặp hệ số liên hợp", 2)
p("DFT hai chiều biểu diễn ảnh bằng các thành phần tần số phức. Với DFT toàn ảnh, một hệ số ảnh hưởng đến nhiều pixel sau biến đổi ngược. Có thể điều chỉnh biên độ, pha hoặc phần thực của các hệ số được chọn. Để biến đổi ngược thu về ảnh thực, phép nhúng cần duy trì đối xứng liên hợp và kiểm soát sai số do làm tròn hoặc giới hạn pixel về miền 8 bit [1, 2, 8]. Phép thử sửa phần thực ở dải tần trung bình và cập nhật hệ số liên hợp tương ứng.")

doc.add_page_break()
h("4. An toàn và tiêu chí đánh giá")
p("Theo Cachin, việc phân biệt ảnh mang với ảnh stego có thể mô hình hóa thành bài toán kiểm định hai giả thuyết trên hai phân phối. Trong thực nghiệm, bộ phát hiện có thể dùng histogram, quan hệ giữa các hệ số lân cận hoặc các đặc trưng phong phú. Phân tích chuyên biệt của Fridrich và cộng sự cho thấy F5 để lại dấu vết thống kê. UNIWARD minh họa hướng nhúng thích nghi theo chi phí biến đổi cục bộ [3, 6, 9].")
caption("Bảng 2. Đại lượng đo theo kế hoạch đánh giá trên slide 23–24")
table(["Tiêu chí", "Chỉ số và cách đọc"], [
    ("Độ trung thực", "MSE là trung bình bình phương sai lệch pixel. Với ảnh 8 bit, PSNR = 10 log₁₀(255²/MSE), đơn vị dB. SSIM đo mức tương đồng cấu trúc."),
    ("Mức tải", "bpp = số bit tải / số pixel. Với JPEG có thể dùng bpnzAC = số bit tải / số hệ số AC khác 0 trong ảnh mang."),
    ("Khôi phục", "BER = số bit sai / số bit đã nhúng. Ghi thêm số lần khôi phục đúng toàn bộ tải và số lần sai độ dài."),
    ("Độ bền", "Đo BER và tỷ lệ khôi phục chính xác sau mỗi điều kiện xử lý ảnh."),
    ("Khả năng bị phát hiện", "Ghi tỷ lệ báo động giả PFA, tỷ lệ bỏ sót PMD và sai số cân bằng (PFA + PMD)/2. Mức 50% tương ứng mức đoán ngẫu nhiên trong phép thử cân bằng."),
], [4.1, 11.8])
p("PSNR và SSIM mô tả sai lệch ảnh. Khả năng phân biệt ảnh được kiểm tra riêng bằng bộ phát hiện, nguồn ảnh và mức tải đã xác định. Khi huấn luyện bộ phân loại, ảnh mang và mọi biến thể stego từ cùng ảnh phải nằm trong cùng một tập.")
h("5. Thiết kế thử nghiệm và mã nguồn mở")
p("Thử nghiệm dùng bốn ảnh xám 8 bit 512 × 512 từ scikit-image (camera, brick, grass, gravel) và ba tải nhị phân cố định 164, 328, 655 byte. Mức tải mục tiêu là 0,005, 0,01, 0,02 bpp. Mỗi mức dùng cùng tải trên mọi ảnh và phương pháp. Ba cấu hình QIM dùng cùng bước 8 và lưu PNG. F5 dùng f5stegojs 0.1.2, với ảnh mang được tạo từ cùng nguồn ở JPEG Q = 95 [8, 10].")
p("Các phép đo chất lượng dùng cặp ảnh mang và stego của từng nhánh. Mỗi ảnh stego được đọc trực tiếp, rồi được giải mã và lưu thành JPEG tại Q = 90, 75, 50 bằng Pillow. Thử nghiệm gồm 48 ảnh stego và 192 lượt trích. BER để trống khi độ dài dữ liệu trích khác tải đã nhúng. Mức tải dùng bpp thực tế; sức chứa tối đa và bpnzAC nằm ngoài phạm vi đợt chạy.")

doc.add_page_break()
h("6. Kết quả thử nghiệm")
methods = ["DCT-QIM", "DWT-QIM", "DFT-QIM", "F5"]
mid = {(row["method"], row["channel"]): row for row in summary if row["target_bpp"] == "0.01"}


def dec(value, digits):
    return f"{float(value):.{digits}f}".replace(".", ",")


caption("Bảng 3. Chất lượng ảnh stego tại 328 byte (0,01001 bpp), trung bình trên bốn ảnh")
quality_rows = []
for method in methods:
    row = mid[method, "clean"]
    quality_rows.append((method, dec(row["mean_clean_mse"], 4), dec(row["mean_clean_psnr_db"], 2),
                         dec(row["mean_clean_ssim"], 5), f'{row["n_exact_recovery"]}/4'))
table(["Phương pháp", "MSE", "PSNR (dB)", "SSIM", "Trích đúng trực tiếp"],
      quality_rows, [3.2, 2.5, 3, 2.9, 4.3], (1, 2, 3, 4))

caption("Bảng 4. BER trung bình (%) sau xử lý JPEG tại 328 byte")
ber_rows = []
for method in methods:
    row = [method]
    for channel in ("JPEG-90", "JPEG-75", "JPEG-50"):
        record = mid[method, channel]
        value = record["mean_ber_when_valid"]
        row.append(dec(100 * float(value), 2) if value else "Sai độ dài (4/4)")
    ber_rows.append(row)
table(["Phương pháp", "JPEG Q = 90", "JPEG Q = 75", "JPEG Q = 50"],
      ber_rows, [4.2, 3.9, 3.9, 3.9], (1, 2, 3))

clean = [row for row in measurements if row["channel"] == "clean"]
assert len(clean) == 48 and all(row["exact_recovery"] == "1" for row in clean)
f5_after_jpeg = [row for row in measurements if row["method"] == "F5" and row["channel"] != "clean"]
assert len(f5_after_jpeg) == 36 and all(row["decode_status"] == "length_mismatch" for row in f5_after_jpeg)
p("Cả 48/48 lượt đọc trực tiếp khôi phục đúng toàn bộ tải. Ở mức 328 byte, DCT–QIM có BER trung bình 0,18% tại Q = 90, với 1/4 mẫu còn nguyên tải. Tại Q = 75, BER trung bình là 5,06% và 0/4 mẫu còn nguyên tải. Khi chất lượng giảm xuống Q = 50, thứ tự BER giữa DCT–QIM và DFT–QIM thay đổi. F5 trả dữ liệu sai độ dài ở 36/36 lượt sau xử lý JPEG trên cả ba mức tải.")
p("Ba cấu hình QIM chia sẻ mức tải, bước lượng tử, ảnh mang PNG và điều kiện xử lý. F5 dùng ảnh mang JPEG Q = 95, nên PSNR của F5 mô tả sai lệch so với ảnh JPEG đó. Các kết quả gắn với bốn ảnh, vị trí nhúng, tham số và bộ mã hóa đã dùng.")
h("7. Kết luận")
p("Phép thử xác nhận quy trình tạo ảnh stego, trích tải và đo chất lượng ảnh có thể chạy lặp lại. Kết quả trên bốn ảnh cho thấy khả năng khôi phục thay đổi theo cấu hình nhúng và mức nén JPEG. Đánh giá khả năng bị phát hiện cần thêm các cặp ảnh trên BOSSbase 1.01 và một bộ phát hiện đã xác định, chẳng hạn đặc trưng JPEG kết hợp bộ phân loại trong sealwatch. Cần công bố cách chia tập theo ảnh gốc cùng tỷ lệ báo động giả và bỏ sót [11].")

doc.add_page_break()
h("Tài liệu tham khảo")
ref(1, "Nhóm thực hiện. Transform-Domain Image Steganography. Slide học phần, các phần Fundamentals, General Model, Transform-Domain Techniques, Security và Evaluation Plan.")
ref(2, "Mandal, P. C., Mukherjee, I., Paul, G. và Chatterji, B. N. (2022). Digital image steganography: A literature survey. Information Sciences, 609, 1451–1488. Mục 6.2, tr. 1467–1470.", [("DOI", "https://doi.org/10.1016/j.ins.2022.07.120")])
ref(3, "Cachin, C. (1998). An Information-Theoretic Model for Steganography. Information Hiding, LNCS 1525.", [("DOI", "https://doi.org/10.1007/3-540-49380-8_21")])
ref(4, "ITU-T (1992). T.81. Digital Compression and Coding of Continuous-Tone Still Images, Requirements and Guidelines.", [("Khuyến nghị T.81", "https://www.itu.int/rec/T-REC-T.81-199209-I/en")])
ref(5, "Westfeld, A. (2001). F5—A Steganographic Algorithm: High Capacity Despite Better Steganalysis. Information Hiding, LNCS 2137.")
ref(6, "Fridrich, J., Goljan, M. và Hogea, D. (2002). Steganalysis of JPEG Images: Breaking the F5 Algorithm. Information Hiding, LNCS 2578.")
ref(7, "Chen, B. và Wornell, G. W. (2001). Quantization Index Modulation Methods for Digital Watermarking and Information Embedding. Journal of VLSI Signal Processing, 27, 7–33.")
ref(8, "Tài liệu thư viện dùng trong đối chứng DCT–QIM, DWT–QIM và DFT–QIM.", [
    ("SciPy FFT", "https://docs.scipy.org/doc/scipy/reference/generated/scipy.fft.dctn.html"),
    ("PyWavelets", "https://pywavelets.readthedocs.io/en/latest/ref/2d-dwt-and-idwt.html"),
    ("NumPy FFT", "https://numpy.org/doc/stable/reference/generated/numpy.fft.fft2.html"),
])
ref(9, "Holub, V., Fridrich, J. và Denemark, T. (2014). Universal distortion function for steganography in an arbitrary domain. EURASIP Journal on Information Security, 2014, 1.", [("DOI", "https://doi.org/10.1186/1687-417X-2014-1")])
ref(10, "Nguồn tạo mẫu. f5stegojs 0.1.2 (MIT) dùng để nhúng và trích tải F5. Bộ ảnh mẫu lấy từ scikit-image.", [
    ("f5stegojs", "https://github.com/desudesutalk/f5stegojs"),
    ("skimage.data", "https://scikit-image.org/docs/stable/api/skimage.data.html"),
])
ref(11, "Nguồn mở rộng đánh giá. BOSSbase 1.01 cung cấp ảnh mang. sealwatch cung cấp đặc trưng và bộ phân loại. conseal mô phỏng nhúng để tạo mẫu JPEG cho steganalysis.", [
    ("BOSSbase", "https://dde.binghamton.edu/download/"),
    ("sealwatch", "https://github.com/uibk-uncover/sealwatch"),
    ("conseal", "https://github.com/uibk-uncover/conseal"),
])
h("Dữ liệu đối chiếu", 2)
p("Bảng 3–4 lấy từ summary.csv. Tệp measurements.csv chứa số đo theo từng ảnh, mức tải, phương pháp và điều kiện truyền. Script benchmark.py ghi lại tham số thử nghiệm và tạo ảnh mẫu cùng dữ liệu trích.")

doc.save(sys.argv[1])
