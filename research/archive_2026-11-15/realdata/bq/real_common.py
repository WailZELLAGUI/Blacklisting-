"""Shared loaders for the real-data test (Ethereum, BigQuery exports).

Prices: Coin Metrics community data (daily PriceUSD, github.com/coinmetrics/data, csv/eth.csv)
        and the Federal Reserve H.10 EUR rate (github.com/datasets/exchange-rates, data/daily.csv,
        column 'Exchange rate' = euros per US dollar). USDT, USDC and DAI are valued at 1 USD.
"""
from __future__ import annotations

import json
import os

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = "/home/claude/data_raw"
DAY = 86_400

EXCH_LABELS = ["binance", "coinbase", "kraken", "okx", "kucoin", "huobi", "gate-io", "bitfinex", "crypto-com",
               "upbit", "bithumb", "ftx", "gemini", "bitstamp", "bittrex", "poloniex", "hitbtc", "hotbit", "korbit",
               "coinone", "liquid", "nexo", "zb-com", "bitmart", "ascendex", "deribit", "bitmex", "changenow",
               "fiat-gateway", "remitano"]
DEX_LABELS = {"dex", "uniswap", "1inch", "sushiswap", "0x-protocol", "kyberswap", "paraswap", "cowswap", "metamask",
              "balancer", "curve-fi", "bancor", "dydx", "airswap"}
NOT_BAD = {"phish-hack", "heist", "exploit", "scam", "fake-token", "spam-token", "blocked", "take-action", "hacker"}
BAD_SEEDS = {"0xc02aaa39b223fe8d0a0e5c4f27ead9083c756cc2"}  # WETH token contract, wrongly in the ScamSniffer list


def labels():
    p = f"{RAW}/brianleect_etherscan-labels/repo/data/etherscan/combined/combinedAccountLabels.json"
    return {k.lower(): v for k, v in json.load(open(p)).items()}


def hot_wallets(comb=None):
    comb = comb or labels()
    out = {}
    for a, v in comb.items():
        ex = [l for l in v["labels"] if l in EXCH_LABELS]
        if ex:
            out[a] = ex[0]
    return out


def label_class(a, comb, seeds, hot):
    if a in seeds:
        return "seed"
    if a in hot:
        return "exchange"
    if a in comb:
        ls = set(comb[a]["labels"])
        if "tornado-cash" in ls:
            return "mixer"
        if ls & DEX_LABELS:
            return "dex"
        if ls & {"bridge", "layer-2", "arbitrum", "optimism", "polygon-matic", "zksync", "hop-protocol",
                 "across-protocol", "multichain", "synapse", "stargate"}:
            return "bridge"
        return "other-labelled"
    return "unknown"


def price_table(start="2022-06-01", end="2023-12-31"):
    e = pd.read_csv(f"{RAW}/coinmetrics/repo/csv/eth.csv", usecols=["time", "PriceUSD"])
    e["day"] = pd.to_datetime(e.time).dt.tz_localize(None).dt.normalize()
    fx = pd.read_csv(f"{RAW}/fx/repo/data/daily.csv")
    fx = fx[fx.Country == "Euro"].copy()
    fx["day"] = pd.to_datetime(fx.Date)
    days = pd.date_range(start, end)
    eur_per_usd = fx.set_index("day")["Exchange rate"].astype(float).reindex(days).ffill().bfill()
    eth_usd = e.set_index("day").PriceUSD.reindex(days).ffill().bfill()
    return pd.DataFrame({"eth_eur": eth_usd * eur_per_usd, "usd_eur": eur_per_usd, "eth_usd": eth_usd})


def to_eur(df, prices, tcol="t"):
    d = pd.to_datetime(df[tcol], unit="s").dt.normalize()
    p = np.where(df.asset.isin(["ETH", "WETH"]), prices.eth_eur.reindex(d).values, prices.usd_eur.reindex(d).values)
    return df.amount.values * p


def seeds_table():
    s = pd.read_csv(f"{HERE}/seeds_all.csv").set_index("address")
    hack = set(pd.read_csv(f"{HERE}/seeds_hack_excluded.csv").address)
    s["kind"] = np.where(s.index.isin(hack), "hack", np.where(s.index.isin(BAD_SEEDS), "error", "phishing"))
    return s


def load_a(prices):
    a = pd.read_csv(f"{HERE}/results/a_seed_flows.csv", dtype={"counterparty": str})
    a["kind"] = a.kind.replace({"in_total": "in"})
    out = a[a.kind == "out"].copy()
    out["eur"] = to_eur(out, prices)
    inn = a[a.kind == "in"].copy()
    inn["t_mid"] = ((inn.t + inn.t_last) // 2).astype("int64")
    inn["eur"] = to_eur(inn, prices, "t_mid")
    return out, inn


def load_b(prices):
    b = pd.read_csv(f"{HERE}/results/b_first_receivers.csv", dtype={"counterparty": str})
    out = b[b.kind == "out"].copy()
    out["eur"] = to_eur(out, prices)
    inn = b[b.kind == "in_day"].copy()
    inn["eur"] = to_eur(inn, prices)
    return out, inn
