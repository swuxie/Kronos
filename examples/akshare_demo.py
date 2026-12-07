import akshare as ak
import pandas as pd
import os
from datetime import datetime
def main():
    # sh513010 hskj
    # sh562500 jqr

    # ==============================
    # 基本参数
    # ==============================
    symbol = "513010"
    start_date = "20260101"
    end_date = "20261231"

    # CSV 保存目录
    save_dir = "./data"
    os.makedirs(save_dir, exist_ok=True)

    df = None
    data_source = None

    # ==============================
    # 尝试 1：东方财富接口
    # ==============================
    try:
        print("正在尝试东方财富接口...")

        df = ak.fund_etf_hist_em(
            symbol=symbol,
            period="daily",
            start_date=start_date,
            end_date=end_date,
            adjust=""
        )

        if df is not None and not df.empty:
            data_source = "东方财富"
            print("东方财富接口 OK:")
            print(df.tail())
        else:
            print("东方财富接口返回空数据")

    except Exception as e:
        print(f"东方财富接口失败: {type(e).__name__}: {e}")

    # ==============================
    # 尝试 2：新浪财经接口
    # ==============================
    if df is None or df.empty:

        symbol_id = "sh" + symbol

        print("-" * 60)
        print("正在尝试新浪财经接口:", symbol_id)

        try:
            df = ak.fund_etf_hist_sina(
                symbol=symbol_id
            )

            if df is not None and not df.empty:
                # 新浪接口返回完整历史数据
                # 本地筛选日期区间
                df["date"] = pd.to_datetime(df["date"])

                start = pd.to_datetime(start_date)
                end = pd.to_datetime(end_date)

                df = df[
                    (df["date"] >= start) &
                    (df["date"] <= end)
                    ].copy()

                if not df.empty:
                    data_source = "新浪财经"
                    print("新浪财经接口 OK:")
                    print(df.tail())
                else:
                    print("新浪财经接口没有指定日期范围内的数据")

        except Exception as e:
            print(f"新浪财经接口失败: {type(e).__name__}: {e}")

    # ==============================
    # 保存 CSV 文件
    # ==============================
    if df is not None and not df.empty:
        filename = (
            f"{symbol}_stock_data.csv"
        )
        filepath = os.path.join(save_dir, filename)

        # 按日期排序
        date_col = "日期" if "日期" in df.columns else "date"

        df = df.sort_values(by=date_col)

        # 保存 CSV
        df.to_csv(
            filepath,
            index=False,
            encoding="utf-8-sig"
        )

        print("-" * 60)
        print("数据获取成功！")
        print("数据来源:", data_source)
        print("数据条数:", len(df))
        print("保存位置:", os.path.abspath(filepath))

    else:
        print("-" * 60)
        print("两个数据源均未获取到有效数据！")


if __name__ == "__main__":
    main()