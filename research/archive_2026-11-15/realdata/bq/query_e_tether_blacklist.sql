-- Fraudster +1 · real-data test · query (e): how long after its first funds is an address blacklisted?
-- Second, independent blacklist: Tether's USDT blacklist on Ethereum (on-chain event AddedBlackList).
-- Our own seeds (ScamSniffer listing dates) are measured in realdata/timing/measure_tau.py; this query checks the
-- same delay on another blacklist and over a longer window (no 8-month cut).
--
-- Blacklist events: 2022-07-01 to 2024-06-30. USDT transfers: one year before (2021-07-01) to 2024-06-30.
-- Event: AddedBlackList(address _user), topic0 = keccak256 = 0x42e160154868087d6bfdc0ca23d96a1c1cfa32f1b72ba9ba27b69b98a0d819dc
--   (computed with keccak.py). The address is not indexed: it is the last 20 bytes of `data`.
-- USDT contract: 0xdac17f958d2ee523a2206206994597c13d831ec7 (6 decimals).
--
-- Output: one row per blacklisted address.
--   tau: first AddedBlackList event for the address
--   first_in / last_in: first and last USDT received (inside the transfer window)
--   in_usd, in_before_usd, out_before_usd: USDT received in total, received before tau, sent before tau
--   in_after_usd, n_in_after: USDT still received after tau (a blacklisted address can still receive)
--   cut_left: TRUE if the first transfer seen is in the first 7 days of the window (true start may be earlier)
-- Expected cost: logs (one contract, two years) + token_transfers (USDT, three years). Check the estimate
-- shown by BigQuery before running; if it is too high, shorten the two windows the same way.
WITH
bl AS (
  SELECT LOWER(CONCAT('0x', SUBSTR(data, 27, 40))) AS addr, MIN(block_timestamp) AS tau
  FROM `bigquery-public-data.goog_blockchain_ethereum_mainnet_us.logs`
  WHERE block_timestamp >= TIMESTAMP('2022-07-01') AND block_timestamp < TIMESTAMP('2024-07-01')
    AND address = '0xdac17f958d2ee523a2206206994597c13d831ec7'
    AND topics[SAFE_OFFSET(0)] = '0x42e160154868087d6bfdc0ca23d96a1c1cfa32f1b72ba9ba27b69b98a0d819dc'
  GROUP BY addr
),
tr AS (
  SELECT block_timestamp AS ts, LOWER(from_address) AS f, LOWER(to_address) AS t,
         SAFE_CAST(quantity AS FLOAT64) / 1e6 AS usd
  FROM `bigquery-public-data.goog_blockchain_ethereum_mainnet_us.token_transfers`
  WHERE block_timestamp >= TIMESTAMP('2021-07-01') AND block_timestamp < TIMESTAMP('2024-07-01')
    AND address = '0xdac17f958d2ee523a2206206994597c13d831ec7'
    AND (LOWER(to_address) IN (SELECT addr FROM bl) OR LOWER(from_address) IN (SELECT addr FROM bl))
),
inn AS (
  SELECT b.addr, b.tau, tr.ts, tr.usd FROM tr JOIN bl b ON tr.t = b.addr
),
outt AS (
  SELECT b.addr, b.tau, tr.ts, tr.usd FROM tr JOIN bl b ON tr.f = b.addr
),
i AS (
  SELECT addr, MIN(ts) AS first_in, MAX(ts) AS last_in, SUM(usd) AS in_usd,
         SUM(IF(ts < tau, usd, 0)) AS in_before_usd,
         SUM(IF(ts >= tau, usd, 0)) AS in_after_usd,
         COUNTIF(ts >= tau) AS n_in_after
  FROM inn GROUP BY addr
),
o AS (
  SELECT addr, SUM(IF(ts < tau, usd, 0)) AS out_before_usd, MAX(IF(ts < tau, ts, NULL)) AS last_out_before
  FROM outt GROUP BY addr
)
SELECT b.addr, b.tau, i.first_in, i.last_in,
       TIMESTAMP_DIFF(b.tau, i.first_in, HOUR) / 24 AS delay_days,
       i.in_usd, i.in_before_usd, o.out_before_usd, o.last_out_before, i.in_after_usd, i.n_in_after,
       i.first_in < TIMESTAMP('2021-07-08') AS cut_left
FROM bl b
LEFT JOIN i ON i.addr = b.addr
LEFT JOIN o ON o.addr = b.addr
ORDER BY b.tau
