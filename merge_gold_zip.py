import pandas as pd
import os
import glob

# ================= 配置区域 =================
FOLDER_PATH = '.' 
# 必须是标准的6位代码
TARGET_CODE = '088691'  
PRODUCT_NAME = 'Gold_Legacy'
# ===========================================

def process_cot_zips():
    print(f"🚀 开始处理 {PRODUCT_NAME} (精准手术版)...")
    
    zip_files = glob.glob(os.path.join(FOLDER_PATH, "*.zip"))
    all_data_frames = []

    for filename in zip_files:
        try:
            # 读取 ZIP
            df = pd.read_csv(filename, compression='zip', sep=',', low_memory=False)
            
            # 1. 清洗列名
            df.columns = [c.strip() for c in df.columns]
            
            # 2. 找代码列
            code_col = None
            for col in df.columns:
                if 'Contract Market Code' in col or 'CFTC Contract Market Code' in col:
                    code_col = col
                    break
            
            if code_col:
                # === 关键修改：标准化代码格式 ===
                # 1. 转字符串
                df[code_col] = df[code_col].astype(str)
                # 2. 去掉可能存在的 .0 (针对Excel格式留下的痕迹)
                df[code_col] = df[code_col].str.split('.').str[0]
                # 3. 去掉首尾空格
                df[code_col] = df[code_col].str.strip()
                # 4. 自动补零到6位 (例如 88691 -> 088691)
                df[code_col] = df[code_col].str.zfill(6)
                
                # === 关键修改：精确匹配 (==) 而不是包含 (contains) ===
                target_df = df[df[code_col] == TARGET_CODE].copy()
                
                if not target_df.empty:
                    cols_map = {
                        'As of Date in Form YYYY-MM-DD': 'Date',
                        'Open Interest (All)': 'Open_Interest',
                        'Noncommercial Positions-Long (All)': 'NonComm_Long',
                        'Noncommercial Positions-Short (All)': 'NonComm_Short',
                        'Commercial Positions-Long (All)': 'Comm_Long',
                        'Commercial Positions-Short (All)': 'Comm_Short'
                    }
                    existing_cols = [c for c in cols_map.keys() if c in target_df.columns]
                    target_df = target_df[existing_cols]
                    target_df = target_df.rename(columns=cols_map)
                    all_data_frames.append(target_df)
                    
        except Exception as e:
            print(f"   ❌ 读取失败 {filename}: {e}")

    if not all_data_frames:
        print("❌ 失败：没有数据！")
        return

    final_df = pd.concat(all_data_frames, ignore_index=True)

    # 数据清洗
    final_df['Date'] = pd.to_datetime(final_df['Date'])
    num_cols = ['NonComm_Long', 'NonComm_Short', 'Comm_Long', 'Comm_Short', 'Open_Interest']
    for col in num_cols:
        final_df[col] = pd.to_numeric(final_df[col], errors='coerce').fillna(0)
    
    # 计算双轨净持仓
    final_df['Net_NonCommercial'] = final_df['NonComm_Long'] - final_df['NonComm_Short']
    final_df['Net_Commercial'] = final_df['Comm_Long'] - final_df['Comm_Short']
    
    # 排序
    final_df = final_df.sort_values(by='Date')

    # 去重 (保留Open Interest最大的那个，以防万一还有重复)
    # 逻辑：如果同一天有两条数据，保留持仓量大的那个（肯定是主合约）
    final_df = final_df.sort_values(by=['Date', 'Open_Interest'], ascending=[True, False])
    final_df = final_df.drop_duplicates(subset=['Date'], keep='first')

    # 保存
    output_filename = f"{PRODUCT_NAME}_1986_2025_Cleaned.csv"
    final_df.to_csv(output_filename, index=False)
    
    print(f"\n🎉 完美！清洗完毕。")
    print(f"📄 文件: {output_filename}")
    print(f"📊 验证: 2025-10-14 的数据应该是几十万手，而不是几千手。")

if __name__ == "__main__":
    process_cot_zips()