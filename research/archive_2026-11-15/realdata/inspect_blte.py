import sys, pandas as pd, io
p = sys.argv[1]
raw = open(p, 'rb').read().replace(b'\r\n', b'\n').replace(b'\r', b'\n')
df = pd.read_csv(io.BytesIO(raw), low_memory=False)
print(df.shape); print(df.columns.tolist())
df['ts'] = pd.to_datetime(df.block_timestamp.str.replace(' UTC',''), errors='coerce')
print('time span', df.ts.min(), df.ts.max())
for c in ['from_scam','to_scam']: print(c, df[c].value_counts().to_dict())
print('from_category', df.from_category.value_counts().head(10).to_dict())
print('to_category', df.to_category.value_counts().head(10).to_dict())
df['eth'] = pd.to_numeric(df.value, errors='coerce')/1e18
s = df[df.to_scam==1]
print('n distinct scam receivers', s.to_address.nunique(), 'n senders to scam', s.from_address.nunique())
print('ETH sent to scam, quantiles', s.eth.quantile([.1,.25,.5,.75,.9,.99]).round(4).to_dict())
o = df[df.from_scam==1]
print('n distinct scam senders', o.from_address.nunique(), 'distinct recipients', o.to_address.nunique())
print('ETH out of scam, quantiles', o.eth.quantile([.1,.25,.5,.75,.9,.99]).round(4).to_dict())
# per scam address totals
tot_in = s.groupby('to_address').eth.sum(); print('per-scam-address ETH received quantiles', tot_in.quantile([.1,.25,.5,.75,.9]).round(3).to_dict())
# do we have complete histories? outflow/inflow ratio per scam address
inn = s.groupby('to_address').eth.sum(); out = o.groupby('from_address').eth.sum()
j = pd.concat([inn.rename('in'), out.rename('out')], axis=1).fillna(0)
print('scam addrs with both in and out', ((j['in']>0)&(j['out']>0)).sum(), 'of', len(j))
print('out/in ratio quantiles', (j.out/j['in'].replace(0,float('nan'))).quantile([.1,.5,.9]).round(3).to_dict())
