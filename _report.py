"""
生成完整Excel报表
包含4个Sheet：1.概览 2.国家明细 3.展会数据 4.数据质量
"""
import csv, glob, os, re
from datetime import datetime
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REPORT_PATH = os.path.join(BASE_DIR, f"全球电动车储能企业数据报表_{datetime.now().strftime('%Y%m%d_%H%M')}.xlsx")

# 样式定义
HEADER_FONT = Font(name='微软雅黑', size=11, bold=True, color='FFFFFF')
HEADER_FILL = PatternFill(start_color='4472C4', end_color='4472C4', fill_type='solid')
TITLE_FONT = Font(name='微软雅黑', size=16, bold=True, color='1F4E79')
SUBTITLE_FONT = Font(name='微软雅黑', size=12, bold=True, color='2E75B6')
NORMAL_FONT = Font(name='微软雅黑', size=10)
BORDER = Border(
    left=Side(style='thin'),
    right=Side(style='thin'),
    top=Side(style='thin'),
    bottom=Side(style='thin')
)
GREEN_FILL = PatternFill(start_color='C6EFCE', end_color='C6EFCE', fill_type='solid')
YELLOW_FILL = PatternFill(start_color='FFEB9C', end_color='FFEB9C', fill_type='solid')
RED_FILL = PatternFill(start_color='FFC7CE', end_color='FFC7CE', fill_type='solid')


def set_column_widths(ws, widths):
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w


def write_header(ws, headers, row=1):
    for col, h in enumerate(headers, 1):
        cell = ws.cell(row=row, column=col, value=h)
        cell.font = HEADER_FONT
        cell.fill = HEADER_FILL
        cell.alignment = Alignment(horizontal='center', vertical='center')
        cell.border = BORDER


def write_cell(ws, row, col, value, bold=False, fill=None):
    cell = ws.cell(row=row, column=col, value=value)
    cell.font = Font(name='微软雅黑', size=10, bold=bold)
    cell.border = BORDER
    if fill:
        cell.fill = fill
    return cell


def load_all_records():
    """加载所有CSV记录"""
    records = []
    country_counts = {}
    for f in glob.glob(os.path.join(BASE_DIR, '*', '*.csv')):
        if 'bak' in f:
            continue
        country = os.path.basename(os.path.dirname(f))
        with open(f, encoding='utf-8-sig') as fh:
            reader = csv.DictReader(fh)
            for row in reader:
                row['_country_folder'] = country
                records.append(row)
                country_counts[country] = country_counts.get(country, 0) + 1
    return records, country_counts


def create_overview_sheet(wb, records, country_counts):
    """Sheet 1: 概览"""
    ws = wb.active
    ws.title = "1-概览"
    
    # 标题
    ws.merge_cells('A1:F1')
    ws['A1'] = "全球电动车 & 储能企业数据报表"
    ws['A1'].font = TITLE_FONT
    ws['A1'].alignment = Alignment(horizontal='center', vertical='center')
    ws.row_dimensions[1].height = 35
    
    ws.merge_cells('A2:F2')
    ws['A2'] = f"生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | 数据目录：{BASE_DIR}"
    ws['A2'].font = Font(name='微软雅黑', size=9, italic=True, color='666666')
    ws['A2'].alignment = Alignment(horizontal='center')
    
    # 核心指标
    total = len(records)
    has_phone = sum(1 for r in records if r.get('phone', '').strip())
    has_email = sum(1 for r in records if r.get('email', '').strip())
    show_total = sum(1 for r in records if r.get('source', '').startswith('show:'))
    show_phone = sum(1 for r in records if r.get('source', '').startswith('show:') and r.get('phone', '').strip())
    countries = len(country_counts)
    
    row = 4
    ws.merge_cells(f'A{row}:F{row}')
    ws[f'A{row}'] = "一、核心指标"
    ws[f'A{row}'].font = SUBTITLE_FONT
    
    row = 5
    metrics = [
        ("总记录数", total, "条"),
        ("覆盖国家", countries, "个"),
        ("有电话号码", has_phone, f"({has_phone*100//total}%)"),
        ("有邮箱", has_email, "条"),
        ("展会来源数据", show_total, "条"),
        ("展会数据已补电话", show_phone, f"/{show_total} ({show_phone*100//max(show_total,1)}%)"),
    ]
    write_header(ws, ["指标", "数值", "单位/占比"], row=row)
    for i, (name, val, unit) in enumerate(metrics):
        r = row + 1 + i
        write_cell(ws, r, 1, name, bold=True)
        write_cell(ws, r, 2, val)
        write_cell(ws, r, 3, unit)
    
    # Top30进度
    row = 13
    ws.merge_cells(f'A{row}:F{row}')
    ws[f'A{row}'] = "二、Top 30 国家冲刺进度（目标每国2000+）"
    ws[f'A{row}'].font = SUBTITLE_FONT
    
    row = 14
    write_header(ws, ["排名", "国家", "记录数", "有电话", "展会贡献", "进度"], row=row)
    
    sorted_countries = sorted(country_counts.items(), key=lambda x: x[1], reverse=True)
    for rank, (country, count) in enumerate(sorted_countries[:30], 1):
        r = row + rank
        c_records = [x for x in records if x['_country_folder'] == country]
        c_phone = sum(1 for x in c_records if x.get('phone', '').strip())
        c_show = sum(1 for x in c_records if x.get('source', '').startswith('show:'))
        progress = f"{count*100//2000}%"
        
        write_cell(ws, r, 1, rank)
        write_cell(ws, r, 2, country, bold=True)
        write_cell(ws, r, 3, count)
        write_cell(ws, r, 4, c_phone)
        write_cell(ws, r, 5, c_show)
        cell = write_cell(ws, r, 6, progress)
        pct = count*100//2000
        if pct >= 40:
            cell.fill = GREEN_FILL
        elif pct >= 20:
            cell.fill = YELLOW_FILL
        else:
            cell.fill = RED_FILL
    
    # 展会采集成果
    row = 46
    ws.merge_cells(f'A{row}:F{row}')
    ws[f'A{row}'] = "三、展会数据采集成果"
    ws[f'A{row}'].font = SUBTITLE_FONT
    
    row = 47
    write_header(ws, ["展会名称", "导入条数", "覆盖国家数", "主要受益国家", "备注"], row=row)
    
    shows = [
        ("Battery Show India", 219, 8, "印度+206", "印度电池展"),
        ("ees Europe", 113, 23, "德国/法国/意大利等", "欧洲储能展"),
        ("其他展会", 90, 12, "英国+45/美国+14", "英国电池展+西班牙+RE+"),
        ("Intersolar Europe", 41, 16, "德国+20", "慕尼黑太阳能+储能展"),
        ("Battery Show德国馆", 34, 1, "德国+34", "德国电池企业"),
        ("EVS36", 26, 12, "美/日/法/意等", "电动车技术展"),
    ]
    for i, (name, count, ccount, benefit, note) in enumerate(shows):
        r = row + 1 + i
        write_cell(ws, r, 1, name, bold=True)
        write_cell(ws, r, 2, count)
        write_cell(ws, r, 3, ccount)
        write_cell(ws, r, 4, benefit)
        write_cell(ws, r, 5, note)
    
    set_column_widths(ws, [8, 30, 12, 12, 15, 30])


def create_detail_sheet(wb, records):
    """Sheet 2: 国家明细"""
    ws = wb.create_sheet("2-企业明细")
    
    headers = ["#", "国家", "城市", "公司名称", "电话", "邮箱", "网站", "类别", "地址", "来源", "首次发现"]
    write_header(ws, headers)
    
    # 按国家+公司名排序
    sorted_records = sorted(records, key=lambda x: (x['_country_folder'], x.get('company', '')))
    
    for i, r in enumerate(sorted_records, 1):
        row = i + 1
        write_cell(ws, row, 1, i)
        write_cell(ws, row, 2, r.get('_country_folder', ''))
        write_cell(ws, row, 3, r.get('city', ''))
        write_cell(ws, row, 4, r.get('company', ''), bold=True)
        phone_cell = write_cell(ws, row, 5, r.get('phone', ''))
        if not r.get('phone', '').strip():
            phone_cell.fill = RED_FILL
        write_cell(ws, row, 6, r.get('email', ''))
        write_cell(ws, row, 7, r.get('website', ''))
        write_cell(ws, row, 8, r.get('category', ''))
        write_cell(ws, row, 9, r.get('address', ''))
        write_cell(ws, row, 10, r.get('source', ''))
        write_cell(ws, row, 11, r.get('first_seen', ''))
    
    set_column_widths(ws, [6, 22, 15, 40, 20, 25, 35, 25, 30, 20, 15])
    ws.auto_filter.ref = f"A1:{get_column_letter(len(headers))}{len(sorted_records)+1}"
    ws.freeze_panes = 'A2'


def create_show_sheet(wb, records):
    """Sheet 3: 展会数据"""
    ws = wb.create_sheet("3-展会数据")
    
    headers = ["#", "国家", "公司名称", "电话", "邮箱", "网站", "类别", "展位/地址", "来源展会"]
    write_header(ws, headers)
    
    show_records = [r for r in records if r.get('source', '').startswith('show:')]
    show_records.sort(key=lambda x: (x['_country_folder'], x.get('company', '')))
    
    for i, r in enumerate(show_records, 1):
        row = i + 1
        write_cell(ws, row, 1, i)
        write_cell(ws, row, 2, r.get('_country_folder', ''))
        write_cell(ws, row, 3, r.get('company', ''), bold=True)
        phone_cell = write_cell(ws, row, 4, r.get('phone', ''))
        if not r.get('phone', '').strip():
            phone_cell.fill = YELLOW_FILL
        write_cell(ws, row, 5, r.get('email', ''))
        write_cell(ws, row, 6, r.get('website', ''))
        write_cell(ws, row, 7, r.get('category', ''))
        write_cell(ws, row, 8, r.get('address', ''))
        write_cell(ws, row, 9, r.get('source', ''))
    
    set_column_widths(ws, [6, 22, 40, 20, 25, 35, 25, 30, 25])
    ws.auto_filter.ref = f"A1:{get_column_letter(len(headers))}{len(show_records)+1}"
    ws.freeze_panes = 'A2'


def create_quality_sheet(wb, records, country_counts):
    """Sheet 4: 数据质量"""
    ws = wb.create_sheet("4-数据质量")
    
    headers = ["#", "国家", "总记录", "有电话", "电话覆盖率", "有邮箱", "展会数据", "展会有电话", "展会电话覆盖率"]
    write_header(ws, headers)
    
    sorted_countries = sorted(country_counts.items(), key=lambda x: x[1], reverse=True)
    
    for i, (country, count) in enumerate(sorted_countries, 1):
        row = i + 1
        c_records = [x for x in records if x['_country_folder'] == country]
        c_phone = sum(1 for x in c_records if x.get('phone', '').strip())
        c_email = sum(1 for x in c_records if x.get('email', '').strip())
        c_show = [x for x in c_records if x.get('source', '').startswith('show:')]
        c_show_phone = sum(1 for x in c_show if x.get('phone', '').strip())
        
        phone_pct = f"{c_phone*100//max(count,1)}%"
        show_pct = f"{c_show_phone*100//max(len(c_show),1)}%" if c_show else "-"
        
        write_cell(ws, row, 1, i)
        write_cell(ws, row, 2, country, bold=True)
        write_cell(ws, row, 3, count)
        write_cell(ws, row, 4, c_phone)
        pct_cell = write_cell(ws, row, 5, phone_pct)
        if c_phone*100//max(count,1) >= 80:
            pct_cell.fill = GREEN_FILL
        elif c_phone*100//max(count,1) >= 50:
            pct_cell.fill = YELLOW_FILL
        else:
            pct_cell.fill = RED_FILL
        write_cell(ws, row, 6, c_email)
        write_cell(ws, row, 7, len(c_show))
        write_cell(ws, row, 8, c_show_phone)
        write_cell(ws, row, 9, show_pct)
    
    set_column_widths(ws, [6, 25, 10, 10, 12, 10, 12, 14, 16])
    ws.auto_filter.ref = f"A1:{get_column_letter(len(headers))}{len(sorted_countries)+1}"
    ws.freeze_panes = 'A2'


def main():
    print("正在加载所有CSV数据...")
    records, country_counts = load_all_records()
    print(f"已加载 {len(records)} 条记录，覆盖 {len(country_counts)} 个国家")
    
    print("正在生成Excel报表...")
    wb = Workbook()
    
    create_overview_sheet(wb, records, country_counts)
    print("  [1/4] 概览Sheet已生成")
    
    create_detail_sheet(wb, records)
    print(f"  [2/4] 企业明细Sheet已生成（{len(records)}条）")
    
    create_show_sheet(wb, records)
    show_count = sum(1 for r in records if r.get('source', '').startswith('show:'))
    print(f"  [3/4] 展会数据Sheet已生成（{show_count}条）")
    
    create_quality_sheet(wb, records, country_counts)
    print(f"  [4/4] 数据质量Sheet已生成（{len(country_counts)}国）")
    
    wb.save(REPORT_PATH)
    print(f"\n报表已生成：{REPORT_PATH}")
    return REPORT_PATH


if __name__ == '__main__':
    main()
