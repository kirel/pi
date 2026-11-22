# Measured benchmark tables

Generated from durable raw JSONL. A table does not imply that all requested phases have finished.

TTFT and total are client wall times; brackets show min–max, not confidence intervals. Prefill/decode rates use the engine request-time Prometheus histogram sums, not pure kernel timing. Prefill counts exclude prefix-hit tokens. C3 rates divide by summed request times; they are not aggregate GPU throughput. Engine rates are suppressed when global counters do not match this cell or the backend was already busy; original baseline 240K has such interference and is repeated separately as baseline-capacity-clean.

| Arm | Sampling | Context target | C | Think | Cache | Repeats | OK/requests | TTFT s [range] | Total s | Engine prefill tok/s | Engine decode tok/s |
|---|---|---:|---:|---|---|---:|---:|---|---:|---:|---:|
| baseline | greedy | 4096 | 1 | False | cold | 3 | 3/3 | 1.82 [1.82–1.84] | 5.77 | 2265.13 | 64.86 |
| baseline | greedy | 4096 | 1 | False | multiturn | 3 | 3/3 | 0.47 [0.47–0.48] | 4.43 | 2170.16 | 64.69 |
| baseline | greedy | 4096 | 1 | False | reuse | 3 | 3/3 | 0.46 [0.46–0.47] | 4.42 | 2158.34 | 64.73 |
| baseline | greedy | 4096 | 1 | True | cold | 3 | 3/3 | 1.84 [1.83–1.86] | 5.81 | 2254.11 | 64.58 |
| baseline | greedy | 4096 | 1 | True | multiturn | 3 | 3/3 | 0.49 [0.49–0.50] | 4.48 | 2140.58 | 64.23 |
| baseline | greedy | 4096 | 1 | True | reuse | 3 | 3/3 | 0.47 [0.47–0.47] | 4.45 | 2161.89 | 64.41 |
| baseline | greedy | 16384 | 1 | False | cold | 3 | 3/3 | 7.98 [7.86–8.01] | 12.25 | 2061.56 | 59.93 |
| baseline | greedy | 16384 | 1 | False | multiturn | 3 | 3/3 | 0.43 [0.42–0.44] | 4.70 | 1878.97 | 59.81 |
| baseline | greedy | 16384 | 1 | False | reuse | 3 | 3/3 | 0.41 [0.41–0.42] | 4.70 | 1851.06 | 59.72 |
| baseline | greedy | 16384 | 1 | True | cold | 3 | 3/3 | 8.01 [7.96–8.05] | 12.27 | 2060.17 | 60.02 |
| baseline | greedy | 16384 | 1 | True | multiturn | 3 | 3/3 | 0.44 [0.44–0.44] | 4.71 | 1873.86 | 59.91 |
| baseline | greedy | 16384 | 1 | True | reuse | 3 | 3/3 | 0.42 [0.42–0.42] | 4.69 | 1884.99 | 59.89 |
| baseline | greedy | 16384 | 3 | False | cold | 3 | 8/9 | 24.14 [11.21–24.46] | 29.15 | 948.75 | 27.54 |
| baseline | greedy | 16384 | 3 | False | multiturn | 3 | 9/9 | 1.22 [0.42–1.23] | 6.23 | 1126.30 | 48.56 |
| baseline | greedy | 16384 | 3 | False | reuse | 3 | 8/9 | 1.18 [0.41–1.20] | 6.02 | 1114.83 | 49.30 |
| baseline | greedy | 16384 | 3 | True | cold | 3 | 9/9 | 24.13 [11.15–24.46] | 29.37 | 940.32 | 27.42 |
| baseline | greedy | 16384 | 3 | True | multiturn | 3 | 9/9 | 1.27 [0.44–1.27] | 6.27 | 1127.62 | 48.49 |
| baseline | greedy | 16384 | 3 | True | reuse | 3 | 9/9 | 1.22 [0.42–1.22] | 6.21 | 1120.91 | 48.60 |
| baseline | greedy | 32768 | 1 | False | cold | 3 | 3/3 | 17.26 [17.17–17.59] | 21.61 | 1904.43 | 58.41 |
| baseline | greedy | 32768 | 1 | False | multiturn | 3 | 3/3 | 0.95 [0.95–0.97] | 5.36 | 1594.62 | 58.03 |
| baseline | greedy | 32768 | 1 | False | reuse | 3 | 3/3 | 0.94 [0.93–0.94] | 5.34 | 1578.66 | 58.21 |
| baseline | greedy | 32768 | 1 | True | cold | 3 | 3/3 | 17.50 [17.24–17.56] | 21.87 | 1878.79 | 58.48 |
| baseline | greedy | 32768 | 1 | True | multiturn | 3 | 3/3 | 0.95 [0.94–0.97] | 5.31 | 1633.55 | 58.62 |
| baseline | greedy | 32768 | 1 | True | reuse | 3 | 3/3 | 0.93 [0.92–0.93] | 5.29 | 1633.19 | 58.52 |
| baseline | greedy | 32768 | 3 | False | cold | 3 | 7/9 | 48.45 [31.85–52.13] | 57.03 | 789.42 | 16.11 |
| baseline | greedy | 32768 | 3 | False | multiturn | 3 | 9/9 | 2.67 [0.94–2.73] | 8.05 | 988.54 | 43.03 |
| baseline | greedy | 32768 | 3 | False | reuse | 3 | 9/9 | 2.64 [0.93–2.74] | 8.03 | 978.49 | 43.20 |
| baseline | greedy | 32768 | 3 | True | cold | 3 | 9/9 | 47.59 [31.36–51.83] | 56.42 | 801.23 | 19.70 |
| baseline | greedy | 32768 | 3 | True | multiturn | 3 | 9/9 | 2.71 [0.95–2.73] | 8.02 | 1003.39 | 43.37 |
| baseline | greedy | 32768 | 3 | True | reuse | 3 | 9/9 | 2.65 [0.93–2.66] | 7.94 | 1002.47 | 43.63 |
| baseline | greedy | 65536 | 1 | False | cold | 3 | 3/3 | 39.62 [39.48–40.21] | 44.14 | 1657.89 | 56.09 |
| baseline | greedy | 65536 | 1 | False | multiturn | 3 | 3/3 | 1.05 [1.04–1.07] | 5.63 | 1337.36 | 55.70 |
| baseline | greedy | 65536 | 1 | False | reuse | 3 | 3/3 | 1.03 [1.02–1.06] | 5.58 | 1333.60 | 55.98 |
| baseline | greedy | 65536 | 1 | True | cold | 3 | 3/3 | 39.50 [39.33–40.86] | 44.03 | 1663.31 | 56.15 |
| baseline | greedy | 65536 | 1 | True | multiturn | 3 | 3/3 | 1.16 [1.16–1.21] | 5.73 | 1217.39 | 55.81 |
| baseline | greedy | 65536 | 1 | True | reuse | 3 | 3/3 | 1.06 [1.03–1.10] | 5.62 | 1336.20 | 55.95 |
| baseline | greedy | 131072 | 1 | False | cold | 1 | 1/1 | 101.63 [101.63–101.63] | 106.75 | 1291.95 | 49.58 |
| baseline | greedy | 131072 | 1 | False | multiturn | 1 | 1/1 | 1.35 [1.35–1.35] | 6.51 | 811.33 | 49.35 |
| baseline | greedy | 131072 | 1 | False | reuse | 1 | 1/1 | 1.37 [1.37–1.37] | 6.52 | 784.41 | 49.31 |
| baseline | greedy | 131072 | 1 | True | cold | 1 | 1/1 | 98.79 [98.79–98.79] | 103.91 | 1328.99 | 49.81 |
| baseline | greedy | 131072 | 1 | True | multiturn | 1 | 1/1 | 1.36 [1.36–1.36] | 6.49 | 831.05 | 49.70 |
| baseline | greedy | 131072 | 1 | True | reuse | 1 | 1/1 | 1.33 [1.33–1.33] | 6.46 | 810.15 | 49.70 |
| baseline | greedy | 245760 | 1 | False | cold | 1 | 1/1 | 258.36 [258.36–258.36] | 266.12 | — | — |
| baseline | greedy | 245760 | 1 | False | multiturn | 1 | 1/1 | 2.36 [2.36–2.36] | 8.47 | 572.71 | 41.60 |
| baseline | greedy | 245760 | 1 | False | reuse | 1 | 1/1 | 2.53 [2.53–2.53] | 8.95 | — | — |
| baseline | greedy | 245760 | 1 | True | cold | 1 | 1/1 | 258.53 [258.53–258.53] | 264.94 | — | — |
| baseline | greedy | 245760 | 1 | True | multiturn | 1 | 1/1 | 2.27 [2.27–2.27] | 8.40 | 607.90 | 41.48 |
| baseline | greedy | 245760 | 1 | True | reuse | 1 | 1/1 | 2.28 [2.28–2.28] | 8.37 | 597.47 | 41.60 |
| baseline-capacity-clean | greedy | 245760 | 1 | False | cold | 1 | 1/1 | 249.75 [249.75–249.75] | 255.85 | 985.28 | 41.69 |
| baseline-capacity-clean | greedy | 245760 | 1 | False | multiturn | 1 | 1/1 | 2.29 [2.29–2.29] | 8.40 | 606.25 | 41.65 |
| baseline-capacity-clean | greedy | 245760 | 1 | False | reuse | 1 | 1/1 | 2.29 [2.29–2.29] | 8.39 | 589.22 | 41.69 |
| baseline-capacity-clean | greedy | 245760 | 1 | True | cold | 1 | 1/1 | 247.54 [247.54–247.54] | 253.60 | 994.19 | 41.91 |
| baseline-capacity-clean | greedy | 245760 | 1 | True | multiturn | 1 | 1/1 | 2.31 [2.31–2.31] | 8.41 | 607.35 | 41.53 |
| baseline-capacity-clean | greedy | 245760 | 1 | True | reuse | 1 | 1/1 | 2.30 [2.30–2.30] | 8.42 | 596.47 | 41.51 |
| baseline-production-main | production | 4096 | 1 | False | cold | 3 | 3/3 | 1.87 [1.86–1.95] | 6.09 | 2205.77 | 60.74 |
| baseline-production-main | production | 4096 | 1 | False | multiturn | 3 | 3/3 | 0.48 [0.48–0.50] | 4.69 | 2128.66 | 60.85 |
| baseline-production-main | production | 4096 | 1 | False | reuse | 3 | 3/3 | 0.47 [0.47–0.49] | 4.68 | 2099.16 | 60.86 |
| baseline-production-main | production | 4096 | 1 | True | cold | 3 | 3/3 | 1.88 [1.87–1.97] | 6.08 | 2212.18 | 60.84 |
| baseline-production-main | production | 4096 | 1 | True | multiturn | 3 | 3/3 | 0.50 [0.50–0.52] | 4.72 | 2092.74 | 60.64 |
| baseline-production-main | production | 4096 | 1 | True | reuse | 3 | 3/3 | 0.48 [0.48–0.48] | 4.69 | 2107.88 | 60.77 |
| baseline-production-main | production | 16384 | 1 | False | cold | 3 | 3/3 | 8.17 [8.01–8.31] | 12.47 | 2012.85 | 59.47 |
| baseline-production-main | production | 16384 | 1 | False | multiturn | 3 | 3/3 | 0.43 [0.43–0.44] | 4.75 | 1844.41 | 59.24 |
| baseline-production-main | production | 16384 | 1 | False | reuse | 3 | 3/3 | 0.42 [0.41–0.43] | 4.74 | 1808.42 | 59.32 |
| baseline-production-main | production | 16384 | 1 | True | cold | 3 | 3/3 | 8.04 [7.99–8.18] | 12.34 | 2049.20 | 59.46 |
| baseline-production-main | production | 16384 | 1 | True | multiturn | 3 | 3/3 | 0.44 [0.44–0.44] | 4.74 | 1868.13 | 59.45 |
| baseline-production-main | production | 16384 | 1 | True | reuse | 3 | 3/3 | 0.42 [0.42–0.42] | 4.72 | 1882.31 | 59.40 |
| baseline-production-main | production | 16384 | 3 | False | cold | 3 | 9/9 | 24.06 [11.01–24.28] | 29.23 | 948.16 | 27.25 |
| baseline-production-main | production | 16384 | 3 | False | multiturn | 3 | 9/9 | 1.23 [0.42–1.24] | 6.29 | 1120.54 | 48.08 |
| baseline-production-main | production | 16384 | 3 | False | reuse | 3 | 9/9 | 1.19 [0.41–1.20] | 6.26 | 1109.28 | 48.11 |
| baseline-production-main | production | 16384 | 3 | True | cold | 3 | 9/9 | 24.16 [10.95–24.47] | 29.58 | 939.96 | 26.71 |
| baseline-production-main | production | 16384 | 3 | True | multiturn | 3 | 9/9 | 1.27 [0.44–1.33] | 6.42 | 1082.59 | 47.34 |
| baseline-production-main | production | 16384 | 3 | True | reuse | 3 | 9/9 | 1.24 [0.43–1.28] | 6.40 | 1069.62 | 47.44 |
| baseline-production-main | production | 32768 | 1 | False | cold | 3 | 3/3 | 17.44 [17.32–17.52] | 21.88 | 1884.53 | 57.59 |
| baseline-production-main | production | 32768 | 1 | False | multiturn | 3 | 3/3 | 0.94 [0.93–0.97] | 5.38 | 1628.50 | 57.49 |
| baseline-production-main | production | 32768 | 1 | False | reuse | 3 | 3/3 | 0.92 [0.92–0.96] | 5.37 | 1617.03 | 57.49 |
| baseline-production-main | production | 32768 | 1 | True | cold | 3 | 3/3 | 17.47 [17.37–17.78] | 21.92 | 1882.58 | 57.46 |
| baseline-production-main | production | 32768 | 1 | True | multiturn | 3 | 3/3 | 0.95 [0.94–0.95] | 5.40 | 1633.27 | 57.38 |
| baseline-production-main | production | 32768 | 1 | True | reuse | 3 | 3/3 | 0.93 [0.93–0.94] | 5.38 | 1624.43 | 57.46 |
| baseline-production-main | production | 32768 | 3 | False | cold | 3 | 8/9 | 48.52 [31.69–52.32] | 57.15 | 786.87 | 19.23 |
| baseline-production-main | production | 32768 | 3 | False | multiturn | 3 | 9/9 | 2.68 [0.94–2.76] | 8.14 | 983.18 | 42.60 |
| baseline-production-main | production | 32768 | 3 | False | reuse | 3 | 9/9 | 2.63 [0.92–2.71] | 8.04 | 991.64 | 42.91 |
| baseline-production-main | production | 32768 | 3 | True | cold | 3 | 9/9 | 48.34 [31.89–52.15] | 57.35 | 788.76 | 19.35 |
| baseline-production-main | production | 32768 | 3 | True | multiturn | 3 | 9/9 | 2.74 [0.96–2.78] | 8.12 | 987.38 | 42.79 |
| baseline-production-main | production | 32768 | 3 | True | reuse | 3 | 9/9 | 2.69 [0.94–2.71] | 8.06 | 987.85 | 42.99 |
| candidate-fast | production | 4096 | 1 | False | cold | 3 | 3/3 | 1.88 [1.87–1.89] | 3.84 | 2199.32 | 130.51 |
| candidate-fast | production | 4096 | 1 | False | multiturn | 3 | 3/3 | 0.28 [0.27–0.28] | 2.30 | 2099.04 | 126.42 |
| candidate-fast | production | 4096 | 1 | False | reuse | 3 | 3/3 | 0.27 [0.26–0.27] | 2.22 | 2060.10 | 130.43 |
| candidate-fast | production | 4096 | 1 | True | cold | 3 | 3/3 | 1.89 [1.89–1.90] | 3.45 | 2195.14 | 164.04 |
| candidate-fast | production | 4096 | 1 | True | multiturn | 3 | 3/3 | 0.30 [0.29–0.31] | 1.73 | 2071.62 | 177.69 |
| candidate-fast | production | 4096 | 1 | True | reuse | 3 | 3/3 | 0.28 [0.27–0.28] | 1.83 | 2079.33 | 164.06 |
| candidate-fast | production | 16384 | 1 | False | cold | 3 | 3/3 | 8.28 [7.93–8.42] | 10.41 | 1986.13 | 114.53 |
| candidate-fast | production | 16384 | 1 | False | multiturn | 3 | 3/3 | 0.42 [0.41–0.43] | 2.69 | 1877.41 | 111.98 |
| candidate-fast | production | 16384 | 1 | False | reuse | 3 | 3/3 | 0.42 [0.41–0.42] | 2.64 | 1824.16 | 114.57 |
| candidate-fast | production | 16384 | 1 | True | cold | 3 | 3/3 | 8.06 [7.97–8.30] | 9.77 | 2041.93 | 161.04 |
| candidate-fast | production | 16384 | 1 | True | multiturn | 3 | 3/3 | 0.43 [0.43–0.44] | 2.22 | 1909.95 | 142.07 |
| candidate-fast | production | 16384 | 1 | True | reuse | 3 | 3/3 | 0.41 [0.41–0.41] | 1.99 | 1914.07 | 161.90 |
| candidate-fast | production | 16384 | 3 | False | cold | 3 | 8/9 | 17.15 [8.76–25.41] | 27.92 | 1651.07 | 23.30 |
| candidate-fast | production | 16384 | 3 | False | multiturn | 3 | 9/9 | 1.23 [0.42–1.29] | 4.30 | 1101.88 | 75.34 |
| candidate-fast | production | 16384 | 3 | False | reuse | 3 | 9/9 | 1.21 [0.41–1.25] | 4.31 | 1086.83 | 76.32 |
| candidate-fast | production | 16384 | 3 | True | cold | 3 | 9/9 | 16.57 [8.55–25.21] | 26.41 | 1709.26 | 26.10 |
| candidate-fast | production | 16384 | 3 | True | multiturn | 3 | 9/9 | 1.26 [0.43–1.28] | 3.58 | 1123.63 | 99.10 |
| candidate-fast | production | 16384 | 3 | True | reuse | 3 | 9/9 | 1.21 [0.41–1.24] | 3.55 | 1118.68 | 99.27 |
| candidate-fast | production | 32768 | 1 | False | cold | 3 | 3/3 | 17.05 [17.05–17.25] | 19.56 | 1926.92 | 104.76 |
| candidate-fast | production | 32768 | 1 | False | multiturn | 3 | 3/3 | 0.40 [0.40–0.40] | 2.79 | 1554.46 | 106.43 |
| candidate-fast | production | 32768 | 1 | False | reuse | 3 | 3/3 | 0.39 [0.39–0.40] | 2.83 | 1509.31 | 104.81 |
| candidate-fast | production | 32768 | 1 | True | cold | 3 | 3/3 | 17.06 [17.04–17.06] | 18.78 | 1928.49 | 147.02 |
| candidate-fast | production | 32768 | 1 | True | multiturn | 3 | 3/3 | 0.41 [0.41–0.41] | 2.50 | 1551.95 | 122.53 |
| candidate-fast | production | 32768 | 1 | True | reuse | 3 | 3/3 | 0.39 [0.39–0.41] | 2.13 | 1538.92 | 146.85 |
| candidate-fast | production | 32768 | 3 | False | cold | 3 | 9/9 | 35.98 [17.61–52.66] | 55.16 | 1708.81 | 13.00 |
| candidate-fast | production | 32768 | 3 | False | multiturn | 3 | 9/9 | 18.80 [0.40–36.27] | 38.60 | 1733.88 | 12.74 |
| candidate-fast | production | 32768 | 3 | False | reuse | 3 | 9/9 | 35.99 [0.40–52.69] | 55.06 | 1707.88 | 12.82 |
| candidate-fast | production | 32768 | 3 | True | cold | 3 | 9/9 | 36.05 [17.64–52.78] | 54.35 | 1706.37 | 13.47 |
| candidate-fast | production | 32768 | 3 | True | multiturn | 3 | 9/9 | 36.09 [0.42–52.90] | 53.95 | 1705.35 | 13.47 |
| candidate-fast | production | 32768 | 3 | True | reuse | 3 | 9/9 | 36.05 [0.40–52.82] | 54.12 | 1706.93 | 13.44 |
| candidate-long | greedy | 65536 | 1 | False | cold | 3 | 3/3 | 39.51 [38.83–39.62] | 41.35 | 1661.91 | 134.11 |
| candidate-long | greedy | 65536 | 1 | False | multiturn | 3 | 3/3 | 1.36 [1.36–1.39] | 3.48 | 1286.91 | 119.77 |
| candidate-long | greedy | 65536 | 1 | False | reuse | 3 | 3/3 | 1.26 [1.24–1.28] | 3.13 | 1375.11 | 134.32 |
| candidate-long | greedy | 65536 | 1 | True | cold | 3 | 3/3 | 39.30 [39.27–40.73] | 40.94 | 1671.51 | 158.72 |
| candidate-long | greedy | 65536 | 1 | True | multiturn | 3 | 3/3 | 1.37 [1.36–1.40] | 2.94 | 1283.98 | 161.64 |
| candidate-long | greedy | 65536 | 1 | True | reuse | 3 | 3/3 | 1.25 [1.24–1.26] | 2.85 | 1387.31 | 158.69 |
| candidate-long | greedy | 131072 | 1 | False | cold | 1 | 1/1 | 100.46 [100.46–100.46] | 102.65 | 1306.75 | 115.95 |
| candidate-long | greedy | 131072 | 1 | False | multiturn | 1 | 1/1 | 1.74 [1.74–1.74] | 3.83 | 957.71 | 120.77 |
| candidate-long | greedy | 131072 | 1 | False | reuse | 1 | 1/1 | 1.73 [1.73–1.73] | 3.91 | 946.57 | 116.02 |
| candidate-long | greedy | 131072 | 1 | True | cold | 1 | 1/1 | 100.07 [100.07–100.07] | 101.85 | 1312.04 | 142.20 |
| candidate-long | greedy | 131072 | 1 | True | multiturn | 1 | 1/1 | 1.77 [1.77–1.77] | 3.50 | 959.95 | 144.75 |
| candidate-long | greedy | 131072 | 1 | True | reuse | 1 | 1/1 | 1.74 [1.74–1.74] | 3.51 | 955.30 | 142.37 |
| candidate-long | greedy | 245760 | 1 | False | cold | 1 | 1/1 | 260.64 [260.64–260.64] | 263.62 | 944.14 | 84.34 |
| candidate-long | greedy | 245760 | 1 | False | multiturn | 1 | 1/1 | 2.57 [2.57–2.57] | 5.15 | 568.28 | 97.63 |
| candidate-long | greedy | 245760 | 1 | False | reuse | 1 | 1/1 | 2.56 [2.56–2.56] | 5.55 | 556.15 | 84.29 |
| candidate-long | greedy | 245760 | 1 | True | cold | 1 | 1/1 | 260.70 [260.70–260.70] | 262.79 | 943.86 | 119.58 |
| candidate-long | greedy | 245760 | 1 | True | multiturn | 1 | 1/1 | 2.57 [2.57–2.57] | 4.46 | 574.01 | 132.34 |
| candidate-long | greedy | 245760 | 1 | True | reuse | 1 | 1/1 | 2.55 [2.55–2.55] | 4.65 | 564.68 | 119.61 |
| candidate-long-production-main | production | 16384 | 1 | False | cold | 3 | 3/3 | 7.94 [7.94–7.98] | 10.04 | 2070.37 | 124.09 |
| candidate-long-production-main | production | 16384 | 1 | False | multiturn | 3 | 3/3 | 0.96 [0.96–0.97] | 2.99 | 1861.05 | 126.58 |
| candidate-long-production-main | production | 16384 | 1 | False | reuse | 3 | 3/3 | 0.91 [0.90–0.91] | 2.97 | 1936.07 | 123.89 |
| candidate-long-production-main | production | 16384 | 1 | True | cold | 3 | 3/3 | 8.09 [8.02–8.22] | 9.72 | 2035.08 | 153.14 |
| candidate-long-production-main | production | 16384 | 1 | True | multiturn | 3 | 3/3 | 0.51 [0.51–0.53] | 2.03 | 1843.47 | 167.71 |
| candidate-long-production-main | production | 16384 | 1 | True | reuse | 3 | 3/3 | 0.51 [0.50–0.51] | 2.16 | 1830.66 | 153.22 |
| candidate-long-production-main | production | 16384 | 3 | False | cold | 3 | 9/9 | 16.02 [8.32–24.80] | 26.80 | 1775.32 | 24.39 |
| candidate-long-production-main | production | 16384 | 3 | False | multiturn | 3 | 9/9 | 2.85 [0.98–2.87] | 5.67 | 924.18 | 73.63 |
| candidate-long-production-main | production | 16384 | 3 | False | reuse | 3 | 9/9 | 1.86 [0.91–2.80] | 5.54 | 1398.50 | 69.94 |
| candidate-long-production-main | production | 16384 | 3 | True | cold | 3 | 9/9 | 16.93 [8.37–25.14] | 26.46 | 1716.25 | 26.62 |
| candidate-long-production-main | production | 16384 | 3 | True | multiturn | 3 | 9/9 | 1.49 [0.52–1.53] | 3.67 | 1114.65 | 100.95 |
| candidate-long-production-main | production | 16384 | 3 | True | reuse | 3 | 9/9 | 1.44 [0.50–1.49] | 3.58 | 1108.20 | 103.63 |

## Native Hermes tasks

Includes Hermes, the normal LiteLLM Responses path, real tool execution, and local tests. Separate sessions and a disposable fixture; no prerecorded tool-result replays.

| Arm | Task | Think | Passed/repeats | Successful 2 turns s [range] | First turn s [range] | Follow-up s [range] | Tool calls | Invalid argument runs |
|---|---|---|---:|---|---|---|---:|---:|
| baseline | edit | False | 3/3 | 17.15 [16.23–17.19] | 9.79 [9.72–10.14] | 7.01 [6.44–7.47] | 16 | 0 |
| baseline | edit | True | 3/3 | 39.52 [36.11–55.83] | 17.87 [16.56–36.49] | 19.55 [19.34–21.65] | 19 | 0 |
| baseline | retrieval | False | 3/3 | 38.99 [13.90–41.04] | 34.35 [7.03–35.87] | 6.69 [3.12–6.86] | 10 | 0 |
| baseline | retrieval | True | 3/3 | 60.07 [19.08–60.14] | 50.77 [9.92–53.28] | 9.16 [6.86–9.30] | 10 | 0 |
| baseline | source | False | 3/3 | 36.46 [26.97–39.44] | 25.18 [17.52–27.59] | 11.27 [9.45–11.85] | 18 | 0 |
| baseline | source | True | 3/3 | 163.92 [49.32–169.18] | 112.34 [28.73–147.72] | 20.59 [16.20–56.84] | 12 | 0 |
| candidate | edit | False | 3/3 | 6.94 [6.67–11.68] | 4.15 [3.74–8.48] | 2.93 [2.79–3.20] | 15 | 0 |
| candidate | edit | True | 3/3 | 12.49 [10.48–12.72] | 7.45 [5.68–8.22] | 4.80 [4.50–5.04] | 15 | 0 |
| candidate | source | False | 1/3 | 23.92 [23.92–23.92] | 18.09 [18.09–18.09] | 5.83 [5.83–5.83] | 26 | 0 |
| candidate | source | True | 1/3 | 44.53 [44.53–44.53] | 28.54 [28.54–28.54] | 15.99 [15.99–15.99] | 14 | 0 |
| candidate-long-bridge | edit | False | 3/3 | 9.93 [9.65–10.33] | 5.29 [5.11–5.60] | 4.73 [4.36–4.82] | 16 | 0 |
| candidate-long-bridge | edit | True | 3/3 | 16.38 [15.50–19.41] | 9.98 [9.81–10.39] | 6.41 [5.69–9.02] | 18 | 0 |
| candidate-long-bridge | retrieval | False | 3/3 | 9.17 [8.87–34.83] | 7.86 [7.50–33.30] | 1.36 [1.32–1.53] | 13 | 0 |
| candidate-long-bridge | retrieval | True | 3/3 | 41.08 [11.24–42.62] | 38.47 [8.89–39.77] | 2.62 [2.35–2.85] | 12 | 0 |
| candidate-long-bridge | source | False | 3/3 | 27.13 [20.57–68.28] | 19.43 [11.85–59.16] | 8.73 [7.70–9.12] | 22 | 0 |
| candidate-long-bridge | source | True | 3/3 | 55.08 [35.11–63.74] | 29.86 [25.67–48.55] | 15.18 [9.44–25.22] | 17 | 0 |
