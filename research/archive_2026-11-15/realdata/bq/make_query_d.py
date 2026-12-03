"""Builds query (d): what are the 'busy' first receivers, and do swapped coins come back to the seed?
Inputs: phishing seeds that sent money to a busy first receiver (results/busy_hop1_phishing.csv + query a)."""
import pandas as pd
from real_common import price_table, seeds_table, load_a
from keccak import topic

p = price_table(); s = seeds_table(); ph = set(s.index[s.kind == 'phishing'])
ao, _ = load_a(p); ao = ao[ao.seed.isin(ph)]
r = pd.read_csv('results/hop1_roles.csv', index_col=0).role
busy = sorted(r.index[r == 'busy'])
seeds = sorted(ao[ao.counterparty.isin(busy)].seed.unique())
lst = lambda xs: ',\n    '.join(f"'{x}'" for x in xs)
T = dict(V3=topic('Swap(address,address,int256,int256,uint160,uint128,int24)'),
         V2=topic('Swap(address,uint256,uint256,uint256,uint256,address)'),
         WD=topic('Withdrawal(address,uint256)'),
         CURVE=topic('TokenExchange(address,int128,uint256,int128,uint256)'))
WETH = '0xc02aaa39b223fe8d0a0e5c4f27ead9083c756cc2'
DS = 'bigquery-public-data.goog_blockchain_ethereum_mainnet_us'
W = "block_timestamp >= TIMESTAMP('2022-07-01') AND block_timestamp < TIMESTAMP('2023-03-01')"

head = f"""-- Fraudster +1 · real-data test · query (d{{n}}): {{title}}
-- {len(seeds)} phishing seeds that sent money to one of the {len(busy)} 'busy' first receivers (> 1,000 transfers)
-- Window: 2022-07-01 to 2023-02-28, same as queries a-c
WITH
seed_list AS (SELECT a AS addr FROM UNNEST([
    {lst(seeds)}
  ]) AS a),
busy_list AS (SELECT a AS addr FROM UNNEST([
    {lst(busy)}
  ]) AS a),
tok AS (SELECT * FROM UNNEST([
    STRUCT('{WETH}' AS token, 'WETH' AS sym, 18 AS decimals),
    ('0xdac17f958d2ee523a2206206994597c13d831ec7', 'USDT', 6),
    ('0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48', 'USDC', 6),
    ('0x6b175474e89094c44da98b954eedeac495271d0f', 'DAI', 18)])),
"""

d1 = head.format(n=1, title="do swapped coins come back to the seed in the same transaction?") + f"""-- Output: one row per transaction in which a seed sent ETH/WETH/USDT/USDC/DAI to a busy address.
--   tx_from / tx_to: who signed the transaction and which contract it called
--   back_tokens: every ERC-20 token (any token) received by the seed in the same transaction, with raw amounts
-- Expected cost: similar to query a (token_transfers + transactions over 8 months)
pairs AS (
  SELECT t.transaction_hash AS tx, t.block_timestamp AS ts, t.from_address AS seed, t.to_address AS busy,
         k.sym AS asset, SAFE_CAST(t.quantity AS FLOAT64) / POW(10, k.decimals) AS amount
  FROM `{DS}.token_transfers` t JOIN tok k ON t.address = k.token
  WHERE t.{W} AND t.from_address IN (SELECT addr FROM seed_list) AND t.to_address IN (SELECT addr FROM busy_list)
  UNION ALL
  SELECT transaction_hash, block_timestamp, from_address, to_address, 'ETH', CAST(value AS FLOAT64) / 1e18
  FROM `{DS}.transactions`
  WHERE {W} AND from_address IN (SELECT addr FROM seed_list) AND to_address IN (SELECT addr FROM busy_list)
    AND CAST(value AS FLOAT64) > 0
),
meta AS (
  SELECT transaction_hash AS tx, from_address AS tx_from, to_address AS tx_to
  FROM `{DS}.transactions`
  WHERE {W} AND transaction_hash IN (SELECT tx FROM pairs)
),
back AS (
  SELECT t.transaction_hash AS tx, t.to_address AS seed,
         STRING_AGG(CONCAT(t.address, ':', t.quantity), ';') AS back_tokens, COUNT(*) AS n_back
  FROM `{DS}.token_transfers` t
  WHERE t.{W} AND t.transaction_hash IN (SELECT tx FROM pairs) AND t.to_address IN (SELECT addr FROM seed_list)
  GROUP BY 1, 2
)
SELECT p.tx, UNIX_SECONDS(p.ts) AS t, p.seed, p.busy, p.asset, ROUND(p.amount, 6) AS amount,
       m.tx_from, m.tx_to, b.n_back, b.back_tokens
FROM pairs p LEFT JOIN meta m USING (tx) LEFT JOIN back b ON b.tx = p.tx AND b.seed = p.seed
ORDER BY p.seed, t
"""

d2 = head.format(n=2, title="what kind of contract is each busy address, and is WETH unwrapped to ETH in the swaps?") + f"""-- Output part 'topic': for each busy address, the number of events it emitted per event type (top 5 types)
--   {T['V3']} = Uniswap v3-style Swap
--   {T['V2']} = Uniswap v2-style Swap
--   {T['CURVE']} = Curve TokenExchange
-- Output part 'unwrap': transactions of query d1 in which the WETH contract emitted Withdrawal (WETH turned into ETH);
--   the 'src' of the Withdrawal is in topics[1]
-- Topic hashes computed with keccak.py (checked against keccak256("") and the ERC-20 Transfer topic)
-- Expected cost: the logs table over 8 months (address, topics, transaction_hash): check the estimate before running
pairs AS (
  SELECT DISTINCT t.transaction_hash AS tx
  FROM `{DS}.token_transfers` t JOIN tok k ON t.address = k.token
  WHERE t.{W} AND t.from_address IN (SELECT addr FROM seed_list) AND t.to_address IN (SELECT addr FROM busy_list)
  UNION DISTINCT
  SELECT transaction_hash FROM `{DS}.transactions`
  WHERE {W} AND from_address IN (SELECT addr FROM seed_list) AND to_address IN (SELECT addr FROM busy_list)
),
lg AS (
  SELECT address, transaction_hash AS tx, topics FROM `{DS}.logs`
  WHERE {W} AND (address IN (SELECT addr FROM busy_list) OR address = '{WETH}')
),
topic AS (
  SELECT 'topic' AS part, address AS busy, topics[SAFE_OFFSET(0)] AS topic0, COUNT(*) AS n, CAST(NULL AS STRING) AS tx,
         CAST(NULL AS STRING) AS src,
         ROW_NUMBER() OVER (PARTITION BY address ORDER BY COUNT(*) DESC) AS rk
  FROM lg WHERE address IN (SELECT addr FROM busy_list) GROUP BY address, topic0
)
SELECT part, busy, topic0, n, tx, src FROM topic WHERE rk <= 5
UNION ALL
SELECT 'unwrap', NULL, topics[SAFE_OFFSET(0)], 1, tx, topics[SAFE_OFFSET(1)]
FROM lg WHERE address = '{WETH}' AND topics[SAFE_OFFSET(0)] = '{T['WD']}' AND tx IN (SELECT tx FROM pairs)
ORDER BY part, busy, n DESC
"""
open('query_d1_swap_return.sql', 'w').write(d1)
open('query_d2_busy_contracts.sql', 'w').write(d2)
print(len(seeds), 'seeds', len(busy), 'busy;', len(d1), len(d2), 'chars')
