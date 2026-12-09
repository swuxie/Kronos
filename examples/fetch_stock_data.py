
import os
import time
import baostock as bs
import tushare as ts
import pandas as pd
from pathlib import Path

# ==================================================
# 1. 参数配置
# ==================================================

CODE_BS = "sh.562500"
CODE_TS = "562500.SH"

START_DATE = "2025-12-09"
BS_END_DATE = "2026-12-08"
TS_DATE = "2026-12-09"

OUTPUT_FILE = Path("562500_stock_data.csv")

COLUMNS = [
    "日期", "开盘", "收盘",
    "最高", "最低", "成交量", "成交额"
]

# Tushare Token
TOKEN = os.getenv("TUSHARE_TOKEN")

if not TOKEN:
    raise RuntimeError(
        "请先设置环境变量 TUSHARE_TOKEN"
    )


# ==================================================
# 2. BaoStock：获取2026-12-08（包括）之前的数据
# ==================================================

def get_baostock_data():

    print("\n========== BaoStock下载 ==========")

    lg = bs.login()

    if lg.error_code != "0":
        raise RuntimeError(
            f"BaoStock登录失败：{lg.error_msg}"
        )

    try:

        rs = bs.query_history_k_data_plus(
            CODE_BS,
            "date,time,code,open,high,low,close,"
            "volume,amount,adjustflag",
            start_date=START_DATE,
            end_date=BS_END_DATE,
            frequency="15",
            adjustflag="3"
        )

        if rs.error_code != "0":
            raise RuntimeError(
                f"BaoStock请求失败：{rs.error_msg}"
            )

        data = []

        while rs.next():
            data.append(rs.get_row_data())

        if not data:
            raise RuntimeError(
                "BaoStock没有返回ETF 562500的15分钟数据。"
                "请检查该ETF是否受BaoStock分钟行情支持。"
            )

        df = pd.DataFrame(
            data,
            columns=rs.fields
        )

        # BaoStock time格式通常为：
        # YYYYMMDDHHMMSSsss
        df["日期"] = pd.to_datetime(
            df["time"].astype(str).str[:14],
            format="%Y%m%d%H%M%S",
            errors="coerce"
        )

        result = pd.DataFrame({
            "日期": df["日期"],
            "开盘": df["open"],
            "收盘": df["close"],
            "最高": df["high"],
            "最低": df["low"],
            "成交量": df["volume"],
            "成交额": df["amount"]
        })

        for col in COLUMNS[1:]:
            result[col] = pd.to_numeric(
                result[col],
                errors="coerce"
            )

        result = result.dropna()

        # 严格限制日期范围
        result = result[
            (result["日期"] >= pd.Timestamp(START_DATE)) &
            (result["日期"] < pd.Timestamp("2026-12-09"))
        ]

        result = result.drop_duplicates(
            subset=["日期"],
            keep="last"
        )

        result = result.sort_values("日期")

        print("BaoStock记录数：", len(result))

        if not result.empty:
            print("最早记录：", result["日期"].min())
            print("最晚记录：", result["日期"].max())

        return result

    finally:
        bs.logout()


# ==================================================
# 3. Tushare：只获取2026-12-09当天的数据
# ==================================================

def get_tushare_data():

    print("\n========== Tushare下载 ==========")

    ts.set_token(TOKEN)
    pro = ts.pro_api()

    # 只获取12月9日
    df = pro.etf_mins(
        ts_code=CODE_TS,
        freq="15min",
        start_date="2026-12-09 09:00:00",
        end_date="2026-12-09 15:30:00"
    )

    if df is None or df.empty:
        raise RuntimeError(
            "Tushare没有返回2026-12-09的数据。"
            "请检查ETF历史分钟权限，或确认当天数据已入库。"
        )

    print("Tushare原始记录数：", len(df))

    result = df.rename(columns={
        "trade_time": "日期",
        "open": "开盘",
        "close": "收盘",
        "high": "最高",
        "low": "最低",
        "vol": "成交量",
        "amount": "成交额"
    })

    result = result[COLUMNS].copy()

    result["日期"] = pd.to_datetime(
        result["日期"],
        errors="coerce"
    )

    for col in COLUMNS[1:]:
        result[col] = pd.to_numeric(
            result[col],
            errors="coerce"
        )

    result = result.dropna()

    # 确保只保留2026-12-09
    result = result[
        result["日期"].dt.strftime("%Y-%m-%d") == TS_DATE
    ]

    result = result.drop_duplicates(
        subset=["日期"],
        keep="last"
    )

    result = result.sort_values("日期")

    if result.empty:
        raise RuntimeError(
            "Tushare返回的数据不包含2026-12-09"
        )

    print("Tushare有效记录数：", len(result))
    print("最早记录：", result["日期"].min())
    print("最晚记录：", result["日期"].max())

    return result


# ==================================================
# 4. 合并两个数据源
# ==================================================

def merge_data(bs_data, ts_data):

    print("\n========== 合并数据 ==========")

    # BaoStock：截至12月8日
    bs_data = bs_data[
        bs_data["日期"] < pd.Timestamp("2026-12-09")
    ].copy()

    # Tushare：仅12月9日
    ts_data = ts_data[
        ts_data["日期"].dt.strftime("%Y-%m-%d") == TS_DATE
    ].copy()

    # 拼接
    result = pd.concat(
        [bs_data, ts_data],
        ignore_index=True
    )

    # 按日期去重
    result = result.drop_duplicates(
        subset=["日期"],
        keep="last"
    )

    # 排序
    result = result.sort_values(
        "日期"
    ).reset_index(drop=True)

    result = result[COLUMNS]

    return result


# ==================================================
# 5. 保存CSV
# ==================================================

def save_csv(df):

    print("\n========== 保存CSV ==========")

    temp_file = OUTPUT_FILE.with_suffix(".tmp")

    df.to_csv(
        temp_file,
        index=False,
        encoding="utf-8-sig",
        date_format="%Y-%m-%d %H:%M:%S"
    )

    # 成功写入后再替换原文件
    temp_file.replace(OUTPUT_FILE)

    print("CSV保存成功：", OUTPUT_FILE.resolve())


# ==================================================
# 6. 主程序
# ==================================================

def main():

    start_time = time.time()

    # 下载BaoStock历史数据
    bs_data = get_baostock_data()

    # 下载Tushare当天数据
    ts_data = get_tushare_data()

    # 合并
    final_data = merge_data(
        bs_data,
        ts_data
    )

    if final_data.empty:
        raise RuntimeError("合并后数据为空")

    # 检查日期范围
    print("\n========== 最终数据检查 ==========")

    print("BaoStock记录数：", len(bs_data))
    print("Tushare记录数：", len(ts_data))
    print("最终记录数：", len(final_data))

    print("最早日期：", final_data["日期"].min())
    print("最晚日期：", final_data["日期"].max())

    print(
        "重复记录数：",
        final_data["日期"].duplicated().sum()
    )

    # 检查最后一天是否来自Tushare
    print(
        "2026-12-09记录数：",
        len(ts_data)
    )

    # 保存
    save_csv(final_data)

    print("\n========== 数据预览 ==========")
    print(final_data.head(5))
    print(final_data.tail(5))

    print(
        "\n总耗时：",
        round(time.time() - start_time, 2),
        "秒"
    )

    print("\n全部完成！")


if __name__ == "__main__":
    main()
