import akshare as ak
import pandas as pd
import os
from datetime import datetime


def fetch_real_stock_data(stock_code, period="daily", adjust="qfq"):
    """
    使用AKShare获取真实股票数据
    """
    try:
        print(f"📡 正在通过AKShare获取 {stock_code} 的真实股票数据...")

        # 获取股票数据
        # df = ak.stock_zh_a_hist(symbol=stock_code, period=period, adjust=adjust)
        df = ak.fund_etf_hist_sina(symbol="sh" + stock_code)

        if df is None or df.empty:
            print(f"❌ 未获取到 {stock_code} 的数据")
            return None

        # 重命名列以统一格式
        column_mapping = {
            '日期': 'timestamps',
            '开盘': 'open',
            '收盘': 'close',
            '最高': 'high',
            '最低': 'low',
            '成交量': 'volume',
            '成交额': 'amount',
            '振幅': 'amplitude',
            '涨跌幅': 'pct_chg',
            '涨跌额': 'change_amount',
            '换手率': 'turnover'
        }

        # 只映射存在的列
        actual_mapping = {k: v for k, v in column_mapping.items() if k in df.columns}
        df = df.rename(columns=actual_mapping)

        # 确保时间戳格式正确
        df['timestamps'] = pd.to_datetime(df['date'])
        df = df.sort_values('timestamps').reset_index(drop=True)

        # 添加股票代码列
        df['stock_code'] = stock_code

        print(f"✅ 成功获取 {len(df)} 条真实数据")
        # print(f"📈 最新收盘价: {df['close'].iloc[-1]:.2f}元, 涨跌幅: {df['pct_chg'].iloc[-1]:.2f}%")
        print(f"📅 时间范围: {df['timestamps'].min()} 到 {df['timestamps'].max()}")

        return df

    except Exception as e:
        print(f"❌ AKShare数据获取失败: {e}")
        return None


def main():
    # sh513010 hskj
    # sh562500 jqr

    # ==============================
    # 基本参数
    # ==============================
    symbol = "562500"
    start_date = "20261201"
    end_date = "20261207"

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


def save_all_history_stock_data(df, stock_code, save_dir):
    """
    保存股票数据到指定目录
    """
    if df is not None and not df.empty:
        os.makedirs(save_dir, exist_ok=True)
        csv_file = os.path.join(save_dir, f"{stock_code}_stock_data.csv")
        df_reset = df.reset_index()
        df_reset.to_csv(csv_file, encoding='utf-8-sig', index=False)
        print(f"📁 股票数据已保存: {csv_file}")
        return True
    return False


if __name__ == "__main__":
    # sh513010 hskj
    # sh562500 jqr
    df = fetch_real_stock_data("562500")
    if df is not None and not df.empty:
        save_all_history_stock_data(df, "562500", "./data")
    # main()
