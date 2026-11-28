import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.colors as mcolors
from io import BytesIO

st.set_page_config(layout="wide", page_title="Clustering Master Dashboard")

# Initialize storage
if 'summary_sections' not in st.session_state:
    st.session_state.summary_sections = []
if 'accuracy_grid' not in st.session_state:
    st.session_state.accuracy_grid = []

st.sidebar.title("Dashboard Control")
mode = st.sidebar.radio("Select Mode:", ["Summary Metrics", "Individual Accuracies"])

# --- 1. SHARED EXCEL FORMATTING ---

def get_excel_formats(workbook):
    """Defines the Calibri font and Centered alignment for all cells."""
    # Note: Excel uses the system locale for decimal separators. 
    # By default, Python/Pandas writes decimals with '.'
    base = {'font_name': 'Calibri', 'font_size': 11, 'align': 'center', 'valign': 'vcenter'}
    return {
        'title': workbook.add_format({**base, 'bold': True, 'font_size': 12, 'align': 'left'}),
        'header': workbook.add_format({**base, 'bold': True, 'bg_color': '#D9D9D9', 'border': 1}),
        'data': workbook.add_format({**base, 'border': 1}),
        'num': workbook.add_format({**base, 'border': 1, 'num_format': '0.000'}),
        'avg': workbook.add_format({**base, 'bg_color': '#63BE7B', 'bold': True, 'border': 1, 'font_color': 'white'})
    }

colors = ["#F8696B", "#FFEB84", "#63BE7B"]
custom_cmap = mcolors.LinearSegmentedColormap.from_list("excel_traffic", colors)

# --- 2. SUMMARY METRICS MODULE ---

if mode == "Summary Metrics":
    st.title("📊 Summary Metrics Dashboard")
    
    with st.sidebar:
        st.header("Add Summary Section")
        num_devs = st.number_input("Number of Devices", min_value=1, step=1, value=5, key="sum_n")
        sum_files = st.file_uploader("Upload Summary CSVs", type="csv", accept_multiple_files=True, key="sum_f")
        
        if st.button("Add Summary Section") and sum_files:
            temp = []
            for f in sum_files:
                df = pd.read_csv(f)
                df['Metric'] = df['Metric'].str.strip()
                metrics = dict(zip(df['Metric'], df['Value']))
                temp.append({'Dataset': f.name.replace('_summary_metrics.csv', '').replace('_accuracy_results.csv', '').upper(), **metrics})
            st.session_state.summary_sections.append({'num': num_devs, 'data': pd.DataFrame(temp)})
            st.success(f"Added {num_devs} devices summary!")

    def get_sum_table(df, suffix=""):
        # UPDATED MAPPING to include all requested parameters
        mapping = {
            'Dataset': 'Dataset',
            f'Accuracy K-means{suffix}': 'Acc K-Means', f'Accuracy DBSCAN{suffix}': 'Acc DBSCAN', f'Accuracy OPTICS{suffix}': 'Acc OPTICS',
            f'Precision K-means{suffix}': 'Prec K-Means', f'Precision DBSCAN{suffix}': 'Prec DBSCAN', f'Precision OPTICS{suffix}': 'Prec OPTICS',
            f'Recall K-means{suffix}': 'Rec K-Means', f'Recall DBSCAN{suffix}': 'Rec DBSCAN', f'Recall OPTICS{suffix}': 'Rec OPTICS',
            f'DBSCAN eps{suffix}': 'DBSCAN eps', 
            f'DBSCAN Target Clusters' if suffix == "" else f'DBSCAN Target{suffix}': 'DBSCAN Target',
            f'DBSCAN min_samples{suffix}': 'DBSCAN min_samples',
            f'OPTICS min_samples': 'OPTICS min_samples',
            'OPTICS xi': 'OPTICS xi',
            'OPTICS min_cluster_size': 'OPTICS min_size'
        }
        cols = [k for k in mapping.keys() if k in df.columns]
        res = df[cols].rename(columns=mapping)
        avg = res.select_dtypes(include=[np.number]).mean().to_frame().T
        avg['Dataset'] = 'AVG'
        return pd.concat([res, avg], ignore_index=True)

    if st.session_state.summary_sections:
        for sec in st.session_state.summary_sections:
            st.header(f"📍 {sec['num']} DEVICES")
            d_no = get_sum_table(sec['data'], "")
            st.subheader("NO IFAT")
            st.dataframe(d_no.style.apply(lambda x: ['background-color: #63BE7B; color: white; font-weight: bold' if x.Dataset == 'AVG' else '' for i in x], axis=1).format(precision=3))
            
            d_with = get_sum_table(sec['data'], " IFAT")
            st.subheader("WITH IFAT")
            st.dataframe(d_with.style.apply(lambda x: ['background-color: #63BE7B; color: white; font-weight: bold' if x.Dataset == 'AVG' else '' for i in x], axis=1).format(precision=3))
            st.divider()

        def generate_summary_excel(data_list):
            output = BytesIO()
            with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
                workbook = writer.book
                sheet = workbook.add_worksheet("Summary")
                fmts = get_excel_formats(workbook)
                curr_row = 1
                for item in data_list:
                    num, raw = item['num'], item['data']
                    dn = get_sum_table(raw, ""); dw = get_sum_table(raw, " IFAT")
                    
                    # NO IFAT Section
                    sheet.write(curr_row, 1, f"{num} DEVICES", fmts['title']); sheet.write(curr_row, 2, "NO IFAT", fmts['title']); curr_row += 1
                    for c, col in enumerate(dn.columns): sheet.write(curr_row, c+2, col, fmts['header'])
                    for i, r in dn.iterrows():
                        curr_row += 1
                        style = fmts['avg'] if r['Dataset'] == 'AVG' else fmts['data']
                        for c, v in enumerate(r): 
                            sheet.write(curr_row, c+2, v, style if not isinstance(v, (int, float)) else (fmts['avg'] if r['Dataset'] == 'AVG' else fmts['num']))
                    
                    # Gap and WITH IFAT Section
                    curr_row += 2; sheet.write(curr_row, 2, "WITH IFAT", fmts['title']); curr_row += 1
                    for c, col in enumerate(dw.columns): sheet.write(curr_row, c+2, col, fmts['header'])
                    for i, r in dw.iterrows():
                        curr_row += 1
                        style = fmts['avg'] if r['Dataset'] == 'AVG' else fmts['data']
                        for c, v in enumerate(r): 
                            sheet.write(curr_row, c+2, v, style if not isinstance(v, (int, float)) else (fmts['avg'] if r['Dataset'] == 'AVG' else fmts['num']))
                    curr_row += 5
                sheet.set_column('B:Z', 18)
            return output.getvalue()

        st.sidebar.download_button("📥 Download Summary Excel", generate_summary_excel(st.session_state.summary_sections), "Summary_Report.xlsx")

# --- 3. MODE: INDIVIDUAL ACCURACIES ---

elif mode == "Individual Accuracies":
    st.title("🎯 Individual Device Accuracy Grid")
    
    with st.sidebar:
        st.header("Add Section (Bunch)")
        section_label = st.text_input("Section Label", "5 DEVICES")
        acc_files = st.file_uploader("Upload Accuracy CSVs", type="csv", accept_multiple_files=True)
        
        if st.button("Add Section to Grid") and acc_files:
            section_tables = []
            for f in acc_files:
                df = pd.read_csv(f)
                df['Model_Full'] = df['Model'] + " (" + df['Group'].str.title() + ")"
                pivot = df.pivot_table(index='Cluster', columns='Model_Full', values='Accuracy')
                
                priority = ["KMEANS (Without Ifat)", "KMEANS IFAT (With Ifat)", 
                            "DBSCAN (Without Ifat)", "DBSCAN IFAT (With Ifat)", 
                            "OPTICS (Without Ifat)", "OPTICS IFAT (With Ifat)"]
                existing = [p for p in priority if p in pivot.columns]
                pivot = pivot[existing]
                
                section_tables.append({'dataset': f.name.replace('_summary_metrics.csv', '').replace('_accuracy_results.csv', '').upper(), 'table': pivot})
            st.session_state.accuracy_grid.append({'label': section_label, 'tables': section_tables})
            st.success(f"Added {section_label}!")

    if st.session_state.accuracy_grid:
        for section in st.session_state.accuracy_grid:
            st.header(f"📍 {section['label']}")
            for item in section['tables']:
                st.subheader(f"Dataset: {item['dataset']}")
                st.dataframe(item['table'].style.background_gradient(cmap=custom_cmap, axis=None, vmin=0, vmax=1).format("{:.3f}"), use_container_width=True)
            st.divider()

        def generate_grid_excel(grid_data):
            output = BytesIO()
            with pd.ExcelWriter(output, engine='xlsxwriter', engine_kwargs={'options': {'nan_inf_to_errors': True}}) as writer:
                workbook = writer.book
                sheet = workbook.add_worksheet("Accuracy Grid")
                fmts = get_excel_formats(workbook)
                color_config = {'type': '3_color_scale', 'min_color': "#F8696B", 'min_type': 'num', 'min_value': 0, 'mid_color': "#FFEB84", 'mid_type': 'num', 'mid_value': 0.5, 'max_color': "#63BE7B", 'max_type': 'num', 'max_value': 1}
                
                start_col = 1
                for section in grid_data:
                    curr_row = 1
                    sheet.write(curr_row, start_col, section['label'], fmts['title']); curr_row += 1
                    max_cols = 0
                    for item in section['tables']:
                        sheet.write(curr_row, start_col, f"Dataset: {item['dataset']}", fmts['title']); curr_row += 1
                        df_write = item['table'].reset_index()
                        max_cols = max(max_cols, len(df_write.columns))
                        for c, col in enumerate(df_write.columns): sheet.write(curr_row, start_col + c, col, fmts['header'])
                        data_start = curr_row + 1
                        for i, r_vals in df_write.iterrows():
                            curr_row += 1
                            for c, v in enumerate(r_vals):
                                if pd.isna(v): sheet.write(curr_row, start_col + c, "", fmts['data'])
                                else: sheet.write(curr_row, start_col + c, v, fmts['num'] if isinstance(v, (int, float)) else fmts['data'])
                        sheet.conditional_format(data_start, start_col + 1, curr_row, start_col + len(df_write.columns) - 1, color_config)
                        curr_row += 2
                    start_col += max_cols + 2
                sheet.set_column(1, 200, 16)
            return output.getvalue()

        st.sidebar.download_button("📥 Download Grid Excel", generate_grid_excel(st.session_state.accuracy_grid), "Accuracy_Grid_Report.xlsx")

# Reset logic
if st.sidebar.button("🗑️ Reset All"):
    st.session_state.summary_sections = []
    st.session_state.accuracy_grid = []
    st.rerun()