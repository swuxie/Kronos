import os
import time
import baostock as bs
import tushare as ts
import pandas as pd
from pathlib import Path
from datetime import datetime, timedelta
from dateutil.relativedelta import relativedelta

# ==================================================
# 1. 参数配置
# ==================================================
print("\n========== 参数配置 ==========")
# stock code
STOCK_CODE = '562500'
# stock name
STOCK_NAME = 'jqr'
# baostock
CODE_BS = "sh." + STOCK_CODE
# tushare
CODE_TS = STOCK_CODE + ".SH"

# 当前日期
today = datetime.now().date()
# 上一日日期
yesterday = today - timedelta(days=1)
# 一年前的日期
one_year_ago = today - relativedelta(years=1)
# 格式化为 YYYY-MM-dd
today_str = today.strftime("%Y-%m-%d")
yesterday_str = yesterday.strftime("%Y-%m-%d")
one_year_ago_str = one_year_ago.strftime("%Y-%m-%d")

START_DATE = one_year_ago_str
BS_END_DATE = yesterday_str
TS_DATE = today_str

OUTPUT_FILE = Path(f"./stock_data/{STOCK_CODE}_stock_data.csv")

print("stock code:", STOCK_CODE)
print("stock name:", STOCK_NAME)
print("当前日期：", today_str)
print("上一日日期：", yesterday_str)
print("一年前日期：", one_year_ago_str)
print("输出文件：", OUTPUT_FILE)


# ==================================================
# 2. BaoStock：获取上一日日期（包括）之前的数据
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
                f"BaoStock没有返回[{STOCK_CODE}]的15分钟数据。"
                "请检查是否受BaoStock分钟行情支持。"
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

        # index,timestamps,stock_code,open,close,high,low,volume,amount
        result = pd.DataFrame({
            "timestamps": df["日期"],
            "stock_code": STOCK_CODE,
            "open": df["open"],
            "close": df["close"],
            "high": df["high"],
            "low": df["low"],
            "volume": df["volume"],
            "amount": df["amount"]
        })

        # 转换数值类型
        for col in ["open", "high", "low", "close", "volume", "amount"]:
            df[col] = pd.to_numeric(
                df[col],
                errors="coerce"
            )

        # 删除无效数据
        result = result.dropna()

        # 严格限制日期范围
        # result = result[
        #     (result["日期"] >= pd.Timestamp(START_DATE)) &
        #     (result["日期"] < pd.Timestamp("2026-12-09"))
        #     ]
        #
        # result = result.drop_duplicates(
        #     subset=["日期"],
        #     keep="last"
        # )
        # 按时间升序排列
        result = result.sort_values("timestamps")

        # 去重
        result = result.drop_duplicates(
            subset=["timestamps"],
            keep="last"
        )

        # 重置索引，从1开始递增
        result = result.reset_index(drop=True)
        result.insert(
            0,
            "index",
            range(1, len(result) + 1)
        )

        # 调整列顺序 index,timestamps,stock_code,open,close,high,low,volume,amount
        result = result[
            [
                "index",
                "timestamps",
                "stock_code",
                "open",
                "close",
                "high",
                "low",
                "volume",
                "amount"
            ]
        ]

        print("BaoStock记录数：", len(result))
        if not result.empty:
            print("最早记录：", result["timestamps"].min())
            print("最晚记录：", result["timestamps"].max())
            print("前5条数据：")
            print(result.head())
            print("后5条数据：")
            print(result.tail())
        else:
            raise RuntimeError(
                "BaoStock返回的数据为空"
            )

        return result

    finally:
        bs.logout()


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
    save_csv(bs_data)
    return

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
