"""Shared loading for the real-data (BigQuery) test of Fraudster +1."""
import json, csv
import pandas as pd
import numpy as np

BQ = '/home/claude/fraudster_plus1/realdata/bq/'
RAW = '/home/claude/data_raw/'
PRICES = '/home/claude/fraudster_plus1/realdata/prices/prices_daily.csv'

CEX_LABELS = {'abcc','allbit','ascendex','bgogo','binance','binance-deposit','bitcoin-suisse','bitfinex','bithumb',
 'bitmart','bitmex','bitstamp','bittrex','blockfi','celsius-network','changenow','cobinhood','coinbase','coinbit',
 'coinhako','coinlist','coinmetro','coinone','coinsquare','coss-io','crex24','crypto-com','deribit','digifinex',
 'fiat-gateway','ftx','gate-io','gemini','hitbtc','hoo-com','hotbit','huobi','korbit','kraken','kryptono','kucoin',
 'latoken','lcx-ag','liquid','maskex','nexo','okx','paribu','poloniex','quadrigacx','remitano','shapeshift','tidex',
 'topbtc','upbit','wirex','yunbi','zb-com','hot-wallet'}
MIXER = {'tornado-cash','ethereum-mixer','typhoon-cash'}
DEX = {'dex','uniswap','1inch','sushiswap','0x-protocol','0x-protocol-ecosystem','kyberswap','paraswap','cow-protocol',
 'metamask','balancer','curve-fi','bancor','dydx','airswap','tokenlon','dex-ag','pancakeswap','swipeswap','router',
 'loopring','idex','furucombo','zapper-fi','zerion','instadapp','mev-bot','mev-builder','backrunning-bots','sudoswap',
 'opensea','looksrare','rarible','marketplace','gem','superrare','nifty-gateway'}
BRIDGE = {'bridge','layer-2','arbitrum','arbitrum-one','arbitrum-nova','optimism','polygon-matic','hop-protocol',
 'across-protocol','multichain','synapse','celer-network','connext','wormhole','starknet','metis-andromeda',
 'scroll-network','fantom','avalanche','nitro','rhino-fi','ren'}

def labels():
    comb = {k.lower(): v for k, v in json.load(open(RAW + 'brianleect_etherscan-labels/repo/data/etherscan/combined/combinedAccountLabels.json')).items()}
    return comb

def label_cat(addr, comb, seeds):
    if addr in seeds: return 'seed'
    v = comb.get(addr)
    if v is None: return 'unknown'
    ls = set(v['labels'])
    if ls & CEX_LABELS: return 'exchange'
    if ls & MIXER: return 'mixer'
    if ls & BRIDGE: return 'bridge'
    if ls & DEX: return 'dex'
    return 'other'

def exchange_name(addr, comb):
    v = comb.get(addr)
    if v is None: return None
    ls = [l for l in v['labels'] if l in CEX_LABELS]
    return ls[0] if ls else None

def prices():
    p = pd.read_csv(PRICES, parse_dates=['date'])
    p['day'] = (p.date - pd.Timestamp('1970-01-01')) // pd.Timedelta('1D')
    return p.set_index('day')

def to_eur(df, tcol='t', asset='asset', amount='amount'):
    """EUR value: ETH/WETH at the daily ETH price, USDT/USDC/DAI at 1 USD (Fed H.10 EUR/USD)."""
    p = prices()
    day = df[tcol] // 86400
    eth = day.map(p.eth_eur)
    usd = day.map(p.eur_per_usd)
    is_eth = df[asset].isin(['ETH', 'WETH'])
    return np.where(is_eth, df[amount] * eth, df[amount] * usd)

def seeds():
    s = pd.read_csv(BQ + 'seeds_all.csv').set_index('address')
    hack = set(pd.read_csv(BQ + 'seeds_hack_excluded.csv').address)
    bad = {'0xc02aaa39b223fe8d0a0e5c4f27ead9083c756cc2'}
    return s, hack, bad
