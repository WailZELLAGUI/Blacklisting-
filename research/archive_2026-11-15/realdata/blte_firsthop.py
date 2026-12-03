"""First-hop structure of real scam addresses (BLTE dataset, Ethereum, 2017-2019).
Usage: python -I blte_firsthop.py <Dataset.csv> <etherscan accounts dir> <out dir>"""
import sys, io, glob, os, json, numpy as np, pandas as pd
src, labdir, out = sys.argv[1:4]
raw = open(src, 'rb').read().replace(b'\r\n', b'\n').replace(b'\r', b'\n')
df = pd.read_csv(io.BytesIO(raw), low_memory=False)
df['ts'] = pd.to_datetime(df.block_timestamp.str.replace(' UTC', '+00:00'), format='mixed', utc=True)
df['eth'] = pd.to_numeric(df.value, errors='coerce') / 1e18
df = df[df.eth > 0].copy()
EXCH = ['binance','coinbase','kraken','huobi','okx','okex','bitfinex','poloniex','bittrex','kucoin','gemini','bitstamp','gate-io','hitbtc','upbit','bithumb','crypto-com','ftx','liqui','yobit','cex-io','changenow','shapeshift','changelly']
ex = {}
for f in glob.glob(os.path.join(labdir, '*.csv')):
    name = os.path.basename(f)[:-4]
    if any(name.startswith(e) for e in EXCH):
        t = pd.read_csv(f)
        for a in t['Address'].astype(str).str.lower(): ex[a] = name
seeds = sorted(set(df.loc[df.to_scam == 1, 'to_address']) | set(df.loc[df.from_scam == 1, 'from_address']))
rows, rec = [], []
for s in seeds:
    inn = df[df.to_address == s].sort_values('ts'); outt = df[df.from_address == s].sort_values('ts')
    F, O = inn.eth.sum(), outt.eth.sum()
    if F <= 0 or O <= 0: continue
    senders = set(inn.from_address)
    g = outt.groupby('to_address').eth.sum().sort_values(ascending=False)
    sig = g / max(O, F)                          # seed share with the corrected denominator
    # FIFO holding time of value (hours), lot by lot
    lots = list(zip(inn.ts, inn.eth)); hold = []; wts = []; i = 0; rem = lots[0][1] if lots else 0
    for t_out, v in zip(outt.ts, outt.eth):
        while v > 1e-12 and i < len(lots):
            take = min(v, rem)
            if t_out >= lots[i][0]: hold.append((t_out - lots[i][0]).total_seconds() / 3600); wts.append(take)
            v -= take; rem -= take
            if rem <= 1e-12:
                i += 1; rem = lots[i][1] if i < len(lots) else 0
    hold = np.array(hold); wts = np.array(wts)
    med_hold = float(np.average(hold, weights=wts)) if len(hold) else np.nan
    w_sorted = np.argsort(hold); cum = np.cumsum(wts[w_sorted]) / wts.sum() if len(hold) else []
    p50 = float(hold[w_sorted][np.searchsorted(cum, .5)]) if len(hold) else np.nan
    rows.append(dict(seed=s, F_eth=F, out_eth=O, out_over_in=O / F, n_victims=len(senders), n_recipients=len(g),
                     top1_share=float(sig.iloc[0]), n_sig1=int((sig >= .01).sum()), n_sig20=int((sig >= .20).sum()),
                     refund_recipients=int(sum(a in senders for a in g.index)),
                     exch_direct_share=float(g[[a in ex for a in g.index]].sum() / O),
                     hold_median_h=p50, n_in=len(inn), n_out=len(outt),
                     category=(inn.to_category.dropna().iloc[0] if inn.to_category.notna().any() else None)))
    for a, v in g.items():
        rec.append(dict(seed=s, recipient=a, eth=v, sigma=v / max(O, F), is_victim=a in senders, exch=ex.get(a)))
S = pd.DataFrame(rows); R = pd.DataFrame(rec)
os.makedirs(out, exist_ok=True); S.to_csv(f'{out}/blte_seeds.csv', index=False); R.to_csv(f'{out}/blte_recipients.csv', index=False)
q = [.1, .25, .5, .75, .9]
print('seeds with in and out:', len(S), '| labelled exchange addresses loaded:', len(ex))
for c in ['F_eth','n_victims','n_recipients','top1_share','n_sig1','n_sig20','refund_recipients','exch_direct_share','hold_median_h','out_over_in']:
    print(f'{c:18s}', {k: round(float(v), 3) for k, v in S[c].quantile(q).items()})
print('recipient-level sigma: share of recipients with sigma>=1%:', round((R.sigma>=.01).mean(),3), ' >=20%:', round((R.sigma>=.2).mean(),3))
print('value-weighted: share of outflow to recipients with sigma>=1%:', round(R.loc[R.sigma>=.01,'eth'].sum()/R.eth.sum(),3))
print('victims among recipients (refund/inducement):', int(R.is_victim.sum()), 'of', len(R), '; their sigma quantiles', R.loc[R.is_victim,'sigma'].quantile(q).round(4).to_dict())
print('direct-to-labelled-exchange recipients:', int(R.exch.notna().sum()), R.exch.value_counts().head(8).to_dict())
print('seeds by category:', S.category.value_counts().to_dict())
