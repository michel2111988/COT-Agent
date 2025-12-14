import pandas as pd
import glob
import os

def check_first_file():
    # 找到第一个 zip 文件
    files = glob.glob("*.zip")
    if not files:
        print("❌ 没找到zip文件！请确认路径。")
        return

    first_file = files[0]
    print(f"🧐 正在检查文件: {first_file}")

    try:
        # 读取
        df = pd.read_csv(first_file, compression='zip', sep=',', low_memory=False)
        
        print("\n📋 这个文件里所有的列名如下：")
        print("------------------------------------------------")
        # 打印前20个列名，看看长什么样
        for i, col in enumerate(df.columns[:20]):
            print(f"[{i}] {col}")
        print("------------------------------------------------")
        
    except Exception as e:
        print(f"❌ 读取出错: {e}")

if __name__ == "__main__":
    check_first_file()