# Real on-chain test (Google BigQuery, Ethereum)

We test the first steps of our method on real Ethereum data, using Google's public
dataset `bigquery-public-data.goog_blockchain_ethereum_mainnet_us` (free sandbox:
1,000 GB of queries per month, no billing account).

## What we can and cannot see on-chain

| Step of our method | On-chain proxy | Visible? |
|---|---|---|
| Seed (blacklisted address) | ScamSniffer + Etherscan phish-hack labels | yes |
| Fraudster +0 cluster, collector wallet | first hop after the seed | yes |
| Fraudster +1 (customer account at an exchange) | exchange deposit address (one per customer) | yes, if it sweeps to a labelled hot wallet |
| Amount X, seed share | traced amount into the deposit address | yes |
| Concentration (fraud money / all money, ±15 days) | all inflows of the deposit address | yes |
| Second seed | deposit address fed by two blacklisted addresses | yes |
| Pass-through inside the exchange (90 % out in 24 h) | internal ledger | no |
| Same person at another exchange | KYC identity | no |

So the real test covers G1, the concentration part of G2 and the second-seed part of G3.
The exchange-internal parts stay validated by simulation only.

## Queries (run one at a time)

| Query | What it returns | Status |
|---|---|---|
| (a) `query_a_seed_outflows.sql` (v2: `query_a_v2_seed_outflows.sql`, same output, faster) | every transfer leaving the 9,831 seeds, Jul 2022 - Feb 2023 (ETH, WETH, USDT, USDC, DAI), plus what each seed received | done: `results/a_seed_flows.csv` (35,729 rows) |
| (b) `query_b_first_receivers.sql` | for the 5,767 unlabelled first receivers (>= about 80 USD from a phishing seed): every transfer they sent, what they received per day | done: `results/b_first_receivers.csv` (450,992 rows) |
| (c) `query_c_second_receivers.sql` | the same for the 4,245 second receivers (>= 80 EUR traced through a first receiver that is an ordinary wallet) | sent |
| (d) | optional: later inflows (Mar 2023 - Feb 2024) into the deposit accounts found, for a longer check over time | to decide |

## Data choices

- **Seeds.** 9,848 distinct addresses from the ScamSniffer address list (last update Feb 2024) and the
  Etherscan phish-hack labels collected by Forta (Jan 2023). The two lists overlap on fewer than 70
  addresses, so they are close to independent sources. We remove 18 official token contracts
  (USDT, USDC, DAI, WETH, WBTC...; `excluded_seeds.csv` + WETH). All 18 come from the ScamSniffer
  daily archive files (`blacklist/archive/*.json`, added Oct-Dec 2022); none is in ScamSniffer's
  consolidated list `address.json` or in the Etherscan labels. So the curated list is clean on this
  point; the raw daily feed is not, and an exchange that ingests a raw feed must filter it first.
- **Window.** Jul 2022 - Feb 2023 for the seeds' flows; later months are kept for validation over time.
- **Assets.** ETH, WETH, USDT, USDC, DAI. Other tokens have no reliable price in the dataset; drainers
  usually swap them into ETH, which we then see.
- **Dust.** Transfers below 0.001 ETH or 1 USD-stablecoin are dropped (address-poisoning noise).

## Known limits (stated up front)

- Internal ETH transfers (sent by contracts) are not in the `transactions` table; ETH received by a seed
  through a drainer contract is therefore missing from the seed's inflow total. Outflows from a seed
  (an ordinary wallet) are complete.
- Failed transactions are not removed in (a); for simple ETH transfers between wallets they are very rare.
- Exchange hot-wallet labels come from an Etherscan snapshot (2023); deposit addresses of exchanges
  missing from that snapshot are not recognised, so we under-count Fraudster +1 accounts.

## Results of query (a)

- Of 9,831 seeds, 1,828 moved money in the window. 57 of them are DeFi hacks (labels "Exploiter", "Hacker",
  exploit and heist lists): 217 such addresses are in the lists. They are not frauds against customers, so we set
  them aside (`seeds_hack_excluded.csv`).
- The WETH token contract itself is in a ScamSniffer daily archive file (2022-11-02), like the 17 others above;
  it is not in the consolidated `address.json`. Removed. Our seed list had used the union of the archive and
  the consolidated list, which is why it slipped in.
- **1,770 phishing seeds** were active, **1,448** sent money out: 32,270 transfers, in total 39,455 ETH, 1,838 WETH,
  18.4 M USDT, 11.9 M USDC and 2.0 M DAI.
- Where the money went first (number of receiving addresses): 11,493 unlabelled addresses, 2 Tornado Cash pools,
  24 DEX contracts, 18 bridges, 7 exchange hot wallets directly, and **428 other blacklisted addresses**.
- **Seed-to-seed links**: 613 pairs of blacklisted addresses pay each other directly; 59 of these pairs join an
  address of the ScamSniffer list to one of the Etherscan list, two lists that overlap on fewer than 70 addresses.
  This supports the second-seed clue of G3 on real data.
- 1,043 unlabelled receivers got money from two or more phishing seeds (common destination).

## Query budget (sandbox: 1,000 GB per month)

| Query | GB billed |
|---|---|
| check (token transfers since 2026-11-01) | < 1 |
| (a) seed outflows, 8 months | 72.5 |
| (b) first receivers, 12 months + accounts | to report |
| (c) second receivers, 12 months | pending |

## Prices and two rejected options

- **Daily ETH price**: Coin Metrics community data (`csv/eth.csv`, column PriceUSD, github.com/coinmetrics/data).
  **EUR rate**: Federal Reserve H.10 series via github.com/datasets/exchange-rates (`data/daily.csv`, euros per dollar).
  USDT, USDC and DAI are valued at 1 USD.
- Rejected: a daily price computed in query (b) from the volume through the two main Uniswap USDC/WETH pools.
  It ran 5 to 30 % above Coin Metrics (e.g. 1,336 vs 1,066 USD on 2022-07-01), because liquidity
  added or removed in concentrated ranges does not move at the market ratio. We keep the rows but do not use them.
- Rejected: the `accounts` table flag `is_contract`. It marks all 5,743 first receivers found as contracts, including
  plain wallets, so it is not reliable here. We classify receivers by behaviour instead.

## Results of query (b): hop 1

Classification of the 5,767 first receivers (`analyse_hop1.py`, `results/hop1_classes.csv`):
- **deposit account** (456): at least half of what the address sent went to the labelled hot wallets of one exchange.
  The split is clean: 439 of them sent more than 90 %, only 35 addresses sit between 10 % and 90 %.
  Binance 221, Coinbase 85, KuCoin 58, OKX 36, ChangeNOW 13, FTX 12, Remitano 11, HitBTC 7, Gate 5, Crypto.com 4, Huobi 3, Bitstamp 1.
- **service** (206): more than 1,000 transfers in or out in 12 months (above the 95th percentile, 467 inflows).
  Many are DEX or NFT contracts missing from the 2023 label snapshot (e.g. Seaport, Uniswap pools).
- **wallet** (5,105): everything else; candidate collectors, followed with FIFO (`trace_hop2.py`).

Where the 87 M EUR sent by phishing seeds went first (EUR, `results/money_by_destination.csv`):
wallets 52.1 M, Tornado Cash 11.3 M, services 9.5 M, DEX 6.5 M, **exchange deposit accounts 3.7 M**,
other blacklisted addresses 2.4 M, exchange hot wallets directly 0.6 M, bridges 0.6 M.
Through the wallets (FIFO, conservative), 50.7 M EUR is traced one step further: 26.4 M to 9,234 new addresses
(4,245 received at least 80 EUR: query c), 10.0 M to other first-receiver wallets, 4.5 M to DEX, 1.7 M to blacklisted addresses.

Grades of the 456 deposit accounts reached directly (on-chain proxy of the frozen rule, `results/hop1_accounts.csv`):

| | accounts | money received (EUR) | median amount | median concentration | median seed share | first seen <= 7 days before |
|---|---|---|---|---|---|---|
| below G1 | 195 | 0.09 M | 128 | 0.50 | 0.2 % | 52 % |
| G1 only | 185 | 2.88 M | 996 | 0.33 | 5.9 % | 42 % |
| G2 | 66 | 0.65 M | 2,789 | 1.00 | 36 % | 70 % |
| G3 (second seed) | 10 | 0.05 M | 3,777 | 0.99 | 43 % | 50 % |
| our 10k rule | 42 | 3.10 M | 14,190 | 0.74 | | 57 % |

- 25 of the 42 accounts of the 10k rule are also G2 or G3; G2/G3 add 51 accounts that the 10k rule misses.
- The 17 accounts of the 10k rule that stay below G2 have low concentration: the three largest (OKX, 0.65 M to 0.93 M EUR
  each, one seed) received two to four times more money from elsewhere in the same month. Part of that other money may
  come from the same fraud through wallets not on any list: hop 2 will tell.
- Check over time (not conclusive): a different seed pays the account more than 15 days after the first one for
  7 % of G2 accounts, 9 % of G1-only accounts and 7 % of accounts below G1. The event is rare (36 of 456 accounts)
  and our seed flows stop in Feb 2023.
- Not visible on-chain, so not used: pass-through inside the exchange, the victim test, same person at another exchange.

## Prices

- ETH/USD: Coin Metrics community data (`PriceUSD`, daily), github.com/coinmetrics/data, `csv/eth.csv`.
- EUR/USD: US Federal Reserve H.10 daily rates (via github.com/datasets/exchange-rates, `data/daily.csv`),
  carried forward over weekends and holidays.
- USDT, USDC and DAI are valued at 1 USD.
- We first tried a price from the USDC and WETH volumes of the two main Uniswap pools (in query b);
  the daily ratio is off by up to 40 % (liquidity moves and multi-hop routes), so we do not use it.
- Output: `realdata/prices/prices_daily.csv`.

## Results of query (b): first receivers

All amounts in EUR at the daily price. Phishing seeds sent 87.2 M EUR in the window.

| Where the seeds' money went first | Share of value |
|---|---|
| unlabelled addresses | 75.7 % |
| Tornado Cash (mixer) | 13.0 % |
| DEX contracts | 7.6 % |
| other blacklisted addresses | 2.0 % |
| exchange hot wallets, directly | 0.7 % |
| bridges | 0.7 % |

Roles of the 5,767 unlabelled first receivers (>= about 80 USD), from what they did next:

| Role | Rule | Addresses | Received directly from seeds |
|---|---|---|---|
| exchange deposit address (Fraudster +1 candidate) | >= 50 % of what it sends goes to a labelled exchange hot wallet | 454 | 3.68 M EUR |
| forwarder (collector, Fraudster +0) | sends money on, mostly not to exchanges | 4,804 | 51.73 M EUR |
| very busy (service) | more than 1,000 distinct transfers out | 92 | 9.30 M EUR |
| holder | sent nothing in the window | 417 | 0.55 M EUR |

Deposit addresses by exchange: Binance 219, Coinbase 85, KuCoin 58, OKX 36, ChangeNOW 13, FTX 12,
Remitano 11, HitBTC 7, Gate.io 5, Crypto.com 4, Huobi 3, Bitstamp 1.

FIFO through the forwarders (taint passed on between forwarders, 4 rounds until stable): 36.7 M EUR of
traced fraud money reaches 11,141 new unlabelled addresses; 4,540 of them receive at least 100 EUR and
go into query (c).

The contract/wallet flag of the `accounts` view came back as "contract" for every address, which cannot be
right for exchange deposit addresses; we do not use it.

## Results of query (c) and of the real-data test

Code: `realdata/analysis/` (`common.py`, `hop.py`, `grades_real.py`, `run_check.py`, `run_check2.py`).

**Second receivers.** Of the 4,540 second receivers, 580 are exchange deposit addresses, 3,621 forward the money
again, 198 keep it and 141 are very busy services. With the 454 found at hop 1, we have **1,034 deposit addresses**.

**Candidates (before 2023-03-01).** 1,463 pairs (seed, deposit address), 1,011 deposit addresses, 514 seeds.
8.2 M EUR of the 87.2 M EUR sent by the phishing seeds reach these deposit addresses within two hops (9.4 %):
4.27 M EUR directly, 3.94 M EUR through one forwarder. Per account: median 577 EUR, 90th percentile 8,718 EUR.

**Grades on-chain.** We apply the frozen rule of the second test (`results2/D/rule.json`) with only what is
visible on-chain: amount X, seed share (X / max(money sent, money received by the seed)), concentration over
+/- 15 days, second seed (>= 5 %). Pass-through in 24 h, same person at another exchange, common destination of
withdrawals and victim status are inside the exchange's books and are left out, so G2 and G3 are lower bounds.

| Grade (best pair of the account) | Accounts | Median X (EUR) | Total X (M EUR) | Median concentration |
|---|---|---|---|---|
| 0 (not flagged) | 471 | 230 | 0.35 | 0.45 |
| G1 | 420 | 1,068 | 4.88 | 0.31 |
| G2 | 103 | 3,498 | 2.80 | 1.00 |
| G3 | 17 | 6,417 | 0.17 | 0.88 |
| EUR 10k rule | 83 | | | |

G2 or G3 and the EUR 10k rule share 41 accounts; 79 accounts are G2 or G3 but below 10k, and 42 accounts
receive >= 10k but are not G2 (most of their money is not fraud money: concentration < 50 %).
By exchange: Binance 512 accounts, Coinbase 176, KuCoin 106, OKX 81, ChangeNOW 29, FTX 21.

**Check over time (no ground truth on-chain, so a proxy).** At four cutoffs (1 Sep, 1 Oct, 1 Nov, 1 Dec 2022)
we grade each deposit address with data before the cutoff only, then look at the next 90 days: is it paid again
(>= 100 EUR, directly or through forwarders) by a blacklisted seed, either one it was already linked to
("same") or a new one ("new")? 2,039 cases, 690 accounts; 95 % intervals by bootstrap over accounts.

| Group | Accounts | Paid again, same seed | Paid by a new seed | Either |
|---|---|---|---|---|
| all deposit addresses | 690 | 9.0 % | 6.0 % | 13.5 % [11.3-15.9] |
| not flagged (grade 0) | 335 | 6.6 % | 5.5 % | 11.8 % [8.9-14.8] |
| G1 | 376 | 11.1 % | 6.4 % | 14.9 % [11.8-18.2] |
| G2 | 85 | 15.2 % | 5.3 % | 17.3 % [10.4-24.2] |
| G3 | 10 | 34.6 % | 26.9 % | 38.5 % [11.6-73.1] |
| EUR 10k rule | 62 | 15.1 % | 0.0 % | 15.1 % [7.5-24.1] |
| G2, not 10k | 57 | 15.7 % | 7.8 % | 18.7 % [10.5-27.6] |

Reading: the rate rises with the grade (12 % -> 15 % -> 17 % -> 38 %). G2 reaches the EUR 10k rule's rate while
finding 57 accounts the 10k rule misses. G3 (second seed) is the strongest signal, on few accounts. No account
flagged by the 10k rule was paid by a new seed. This is a proxy ("the account keeps receiving fraud money"),
not a measure of precision; the samples are small and the intervals wide.

**Limits of this real-data test.** Hop 3 and beyond are not traced; 13 % of the money goes straight to Tornado
Cash and 7.6 % to DEX contracts; exchange labels are an Etherscan snapshot from 2023 (no Bybit or MEXC);
internal ETH transfers are missing; one deposit address is treated as one customer account.

**Is the trend significant?** Cluster bootstrap over accounts (3,000 resamples), outcome "paid again (either)":

| Comparison | Difference | 95 % interval | Share of resamples <= 0 |
|---|---|---|---|
| slope per grade step (0 -> 3) | +3.0 points | [-0.2, +6.5] | 0.033 |
| G3 vs not flagged | +26.6 points | [-0.4, +61.2] | 0.026 |
| G2 or G3 vs not flagged | +5.5 points | [-1.6, +13.4] | 0.072 |
| G1 or more vs not flagged | +3.1 points | [-1.0, +7.5] | 0.073 |
| G2 or G3 vs EUR 10k rule | +2.2 points | [-6.5, +10.7] | 0.295 |

So the direction matches the simulation, but on this sample the effect is borderline: the trend and the G3 gap are
positive in about 97 % of resamples, while all two-sided 95 % intervals still include zero. We present the real-data
test as a consistency check of the on-chain part of the rule, not as a confirmation.

## Busy first receivers and query (d)

92 first receivers are 'busy' (> 1,000 transfers); they got 9.3 M EUR (14.2%) of the money phishing seeds sent to
classified first receivers (`results/busy_hop1_phishing.csv`). None is in the 2023 Etherscan snapshot we used.
A second label set (github.com/dawsbot/eth-labels, `data/csv/accounts.csv`, commit of 25 Sep 2026) names 9 of
them, 49.7% of that money: Tokenlon AMM Wrapper and RFQ, MetaMask Swaps Spender, Velora (ParaSwap) v5 Augustus
Swapper, deBridge and XY Finance bridges (`results/busy_hop1_labelled.csv`). The other 83 are not labelled.

Query (d1) `query_d1_swap_return.sql`: for each transfer from a seed to a busy address, who signed the transaction,
which contract it called, and which tokens came back to the seed in the same transaction.
Query (d2) `query_d2_busy_contracts.sql`: the event types each busy address emits (Uniswap v2/v3 Swap, Curve
TokenExchange; topic hashes from `keccak.py`, checked against two known values) and whether WETH was turned into
ETH in those transactions (ETH sent inside a transaction is not in this dataset).
Both are built by `make_query_d.py`.

## Collector stop rate (for the simulator)

`results/collector_stop_per_seed.csv`: 293 phishing seeds send >= 90% of their money to one forwarding wallet
(collector or busy); the trace stops for 26 (8.9%, bootstrap 95% CI 5.8-12.3%; 3.4% of the money):
8 busy wallets and 18 collectors that pass nothing on within 180 days. 35.4% of the 1,448 phishing seeds that
send money send >= 90% of it to one address (BLTE: 67%).

The 90% cutoff that defines a collector is our choice (no source). Swept on the same data (bootstrap 95% CI):

| Cutoff: top recipient gets at least | Seeds with such a recipient | Forwarding collectors | Trace stops at the collector |
| --- | --- | --- | --- |
| 50% | 71.2% | 658 | 7.3% [5.5-9.3] |
| 60% | 60.1% | 547 | 7.1% [5.1-9.3] |
| 70% | 51.5% | 461 | 7.2% [4.8-9.8] |
| 80% | 43.2% | 373 | 7.2% [4.8-10.2] |
| 90% | 35.4% | 293 | 8.9% [5.8-12.3] |
| 95% | 31.8% | 257 | 9.3% [5.8-12.8] |
| 99% | 26.7% | 208 | 8.7% [4.8-12.5] |

The stop rate does not depend on the cutoff, so the simulator fixes it at 8.9%. The share of seeds with a
collector does, so each simulated world draws it between 26.7% and 71.2% (`experiments7.py`).

## Timing: blacklisting date vs activity (`../timing/measure_tau.py`, query e)

Measured on our own phishing seeds that have a ScamSniffer listing date (551 seeds whose first inflow is inside the
query window, listed before 2023-03-01). Listing date = day the address entered ScamSniffer's daily archive.

| | value |
|---|---|
| delay first inflow -> listing, quantiles 10/25/50/75/90 % | -4.5 / 0.5 / 6.1 / 27.5 / 68.5 days |
| listed before the first inflow / 0-7 d / 8-30 d / 31-180 d | 18.7 % / 33.4 % / 23.8 % / 24.1 % |
| share of EUR sent by the seeds after listing | 66.2 % |
| seeds still sending after listing | 92.2 % |
| seed active span (first to last inflow), median / 75 % / 90 % | 27.8 / 77.9 / 132.4 days |
| first traced arrival at a deposit account - listing, median | +8.6 days |
| pairs (seed, deposit account) whose first traced money arrives by tau / tau+7 d / tau+30 d | 34.8 % / 47.9 % / 73.7 % |

Limits: 8-month window, so long delays (> 180 d) and late arrivals (after Feb 2023) are cut; the shares above are
upper bounds for "already arrived". Query (e) measures the same delay on Tether's USDT blacklist over two years.

**Query (e) result** (`../timing/e_tether_blacklist.csv`, `../timing/measure_tether.py`; lighter windows: blacklist events
2023, USDT transfers 2022-07-01 to 2024-06-30). 438 blacklisted addresses, 274 received USDT in the window, 261 used.

| | Tether (USDT freeze) | ScamSniffer (our seeds) |
|---|---|---|
| delay first inflow -> blacklist, quantiles 10/25/50/75/90 % | 0.8 / 4.1 / 26.2 / 98.3 / 246.9 d | -4.5 / 0.5 / 6.1 / 27.5 / 68.5 d |
| before first inflow / 0-7 d / 8-30 d / 31-180 d / > 180 d | 1.1 / 31.0 / 20.3 / 32.6 / 14.9 % | 18.7 / 33.4 / 23.8 / 24.1 / (cut) % |
| money still arriving after blacklist | 0.4 % of USDT (22 % of addresses get something) | 66 % of EUR sent after listing |
| already sent out before blacklist (amount-weighted) | 84.4 % | - |

Two kinds of blacklist: an early-warning list (ScamSniffer) comes early and the address keeps working after it; a
freeze (Tether) comes late, after most of the money has left. Neither matches the simulator's 2-20 days.
