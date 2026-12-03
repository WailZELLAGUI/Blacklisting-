# Real data (first pass, 9 Nov 2026)

Raw downloads live outside the project in /home/claude/data_raw/ (one folder per source, untouched).

## What was downloaded

| Source | What it holds | Size here | Status |
|---|---|---|---|
| BLTE, Al-E'mari et al. 2021 (github.com/salam-ammari/Labeled-Transactions-based-Dataset-of-Ethereum-Network) | 71,250 real Ethereum transactions, Oct 2017 to Oct 2019, scam and phishing labels from EtherScamDB | 8 MB zip | used |
| OFAC SDN digital currency addresses (github.com/0xB10C/ofac-sanctioned-digital-currency-addresses, branch `lists`) | 1,074 sanctioned addresses (XBT 532, TRX 272, ETH 123, USDT 94, ...) | small | ready as seeds |
| ScamSniffer scam-database | 2,530 blacklisted addresses + 1,598 dated snapshots (2022 to 2026) | 49 MB | ready as seeds, dated |
| Forta labelled-datasets | 6,726 phishing addresses, 7,780 Etherscan malicious labels | 2 MB | ready as seeds |
| Etherscan labels (brianleect) | 23,288 labelled accounts, incl. exchange hot wallets | 41 MB | ready for exchange endpoints |
| Elliptic++ (git-disl) | Bitcoin wallets, features, edges | pointers only | Git LFS blocked from this workspace |
| Ransomware dataset (behas) | ransomware seed and collector addresses | pointers only | Git LFS blocked |

Blocked from this workspace: Dropbox (EthereumHeist), Kaggle, UCI, Zenodo, Ransomwhere API, Etherscan API, BigQuery without credentials.

## Script

`blte_firsthop.py <Dataset.csv> <etherscan accounts dir> <out dir>`
writes `out/blte_seeds.csv` (one row per scam address) and `out/blte_recipients.csv` (one row per seed and recipient).
Run with `python3 -I`.

## Main numbers (129 scam addresses with both inflow and outflow)

- Amount collected per address: median 7.0 ETH, 90th percentile 93.7 ETH.
- First hop: 51% of addresses pay exactly one recipient; 67% send at least 90% to one recipient.
- Holding time of the median coin: 20% leave within 1 h, 38% within 24 h, 65% within 7 days, 84% within 30 days.
- 17% of addresses pay back at least one of their own victims. Those refunds are small: median seed share 0.11%.
- Seed-share floor test: at 1%, 19% of refunded victims pass and 98.9% of the value sent to non-victims is kept; at 5%, 9% of victims pass and 95.5% of the value is kept.

Limits: ETH only (no tokens), 2017 to 2019, first hop only, no exchange-internal data.
