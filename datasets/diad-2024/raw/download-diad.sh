#!/bin/bash
# Verify the staged DIAD 2024 raw files (or list what is missing).
# Source: CIC IoT-DIAD 2024 — https://cicresearch.ca/IOTDataset/CIC-IoT-IDAD-Dataset-2024/browse.php
#
# The CIC site checks a registration session: direct curl without it gets
# HTTP 403 'Registration required'. So download in a browser after
# completing the CIC registration form, then place the files under
# raw/flow-based/ and raw/packet-based/ with the layout below and
# run this script — it checks every file's byte size and reports
# what is missing or mismatched. No download URLs are guessed here.
#
# Expected: 127 Flow CSVs (14664844930 bytes) + 15 Packet CSVs (2019643812 bytes).
# The 5 DoS-TCP_Flood files (base + parts 1/2/3/10) are NOT in this
# list on purpose: the CIC server returns them as ~400-560 byte stubs
# with no header. They are broken upstream; do not chase them.
set -u
cd "$(dirname "$0")"
missing=0; bad=0; ok=0
check() { # $1 = relative path, $2 = expected bytes
  if [ ! -f "$1" ]; then echo "MISSING: $1"; missing=$((missing+1)); return; fi
  actual=$(stat -c%s "$1")
  if [ "$actual" != "$2" ]; then echo "SIZE MISMATCH: $1 is $actual bytes, expected $2"; bad=$((bad+1)); return; fi
  ok=$((ok+1))
}
check "flow-based/attack/DDoS/DDoS-ACK_Fragmentation.pcap_Flow.csv" 159613102
check "flow-based/attack/DDoS/DDoS-ACK_Fragmentation1.pcap_Flow.csv" 70939690
check "flow-based/attack/DDoS/DDoS-ACK_Fragmentation10.pcap_Flow.csv" 85408284
check "flow-based/attack/DDoS/DDoS-ACK_Fragmentation11.pcap_Flow.csv" 101914829
check "flow-based/attack/DDoS/DDoS-ACK_Fragmentation12.pcap_Flow.csv" 19333520
check "flow-based/attack/DDoS/DDoS-ACK_Fragmentation2.pcap_Flow.csv" 62655736
check "flow-based/attack/DDoS/DDoS-ACK_Fragmentation3.pcap_Flow.csv" 88817841
check "flow-based/attack/DDoS/DDoS-ACK_Fragmentation4.pcap_Flow.csv" 77640883
check "flow-based/attack/DDoS/DDoS-ACK_Fragmentation5.pcap_Flow.csv" 107458397
check "flow-based/attack/DDoS/DDoS-ACK_Fragmentation6.pcap_Flow.csv" 108091294
check "flow-based/attack/DDoS/DDoS-ACK_Fragmentation7.pcap_Flow.csv" 66183328
check "flow-based/attack/DDoS/DDoS-ACK_Fragmentation8.pcap_Flow.csv" 90984886
check "flow-based/attack/DDoS/DDoS-ACK_Fragmentation9.pcap_Flow.csv" 199082214
check "flow-based/attack/DDoS/DDoS-HTTP_Flood-.pcap_Flow.csv" 246288916
check "flow-based/attack/DDoS/DDoS-ICMP_Flood.pcap_Flow.csv" 5565737
check "flow-based/attack/DDoS/DDoS-ICMP_Flood1.pcap_Flow.csv" 4282020
check "flow-based/attack/DDoS/DDoS-ICMP_Flood10.pcap_Flow.csv" 4034821
check "flow-based/attack/DDoS/DDoS-ICMP_Flood11.pcap_Flow.csv" 4389260
check "flow-based/attack/DDoS/DDoS-ICMP_Flood12.pcap_Flow.csv" 3836585
check "flow-based/attack/DDoS/DDoS-ICMP_Flood13.pcap_Flow.csv" 2950077
check "flow-based/attack/DDoS/DDoS-ICMP_Flood14.pcap_Flow.csv" 3553907
check "flow-based/attack/DDoS/DDoS-ICMP_Flood15.pcap_Flow.csv" 5531382
check "flow-based/attack/DDoS/DDoS-ICMP_Flood16.pcap_Flow.csv" 5508374
check "flow-based/attack/DDoS/DDoS-ICMP_Flood17.pcap_Flow.csv" 2494555
check "flow-based/attack/DDoS/DDoS-ICMP_Flood18.pcap_Flow.csv" 2127995
check "flow-based/attack/DDoS/DDoS-ICMP_Flood19.pcap_Flow.csv" 4296522
check "flow-based/attack/DDoS/DDoS-ICMP_Flood2.pcap_Flow.csv" 5686932
check "flow-based/attack/DDoS/DDoS-ICMP_Flood20.pcap_Flow.csv" 3916845
check "flow-based/attack/DDoS/DDoS-ICMP_Flood21.pcap_Flow.csv" 3824166
check "flow-based/attack/DDoS/DDoS-ICMP_Flood22.pcap_Flow.csv" 3214156
check "flow-based/attack/DDoS/DDoS-ICMP_Flood23.pcap_Flow.csv" 2737848
check "flow-based/attack/DDoS/DDoS-ICMP_Flood24.pcap_Flow.csv" 3232079
check "flow-based/attack/DDoS/DDoS-ICMP_Flood25.pcap_Flow.csv" 5018468
check "flow-based/attack/DDoS/DDoS-ICMP_Flood26.pcap_Flow.csv" 2839348
check "flow-based/attack/DDoS/DDoS-ICMP_Flood3.pcap_Flow.csv" 4164002
check "flow-based/attack/DDoS/DDoS-ICMP_Flood4.pcap_Flow.csv" 8230807
check "flow-based/attack/DDoS/DDoS-ICMP_Flood5.pcap_Flow.csv" 4082342
check "flow-based/attack/DDoS/DDoS-ICMP_Flood6.pcap_Flow.csv" 2486524
check "flow-based/attack/DDoS/DDoS-ICMP_Flood7.pcap_Flow.csv" 1715790
check "flow-based/attack/DDoS/DDoS-ICMP_Flood8.pcap_Flow.csv" 3379735
check "flow-based/attack/DDoS/DDoS-ICMP_Flood9.pcap_Flow.csv" 3680715
check "flow-based/attack/DDoS/DDoS-ICMP_Fragmentation.pcap_Flow.csv" 7458001
check "flow-based/attack/DDoS/DDoS-ICMP_Fragmentation1.pcap_Flow.csv" 9176052
check "flow-based/attack/DDoS/DDoS-ICMP_Fragmentation10.pcap_Flow.csv" 7668811
check "flow-based/attack/DDoS/DDoS-ICMP_Fragmentation11.pcap_Flow.csv" 6118491
check "flow-based/attack/DDoS/DDoS-ICMP_Fragmentation12.pcap_Flow.csv" 9414482
check "flow-based/attack/DDoS/DDoS-ICMP_Fragmentation13.pcap_Flow.csv" 6844913
check "flow-based/attack/DDoS/DDoS-ICMP_Fragmentation14.pcap_Flow.csv" 7082376
check "flow-based/attack/DDoS/DDoS-ICMP_Fragmentation15.pcap_Flow.csv" 5095896
check "flow-based/attack/DDoS/DDoS-ICMP_Fragmentation16.pcap_Flow.csv" 8668131
check "flow-based/attack/DDoS/DDoS-ICMP_Fragmentation17.pcap_Flow.csv" 21945057
check "flow-based/attack/DDoS/DDoS-ICMP_Fragmentation18.pcap_Flow.csv" 4917817
check "flow-based/attack/DDoS/DDoS-ICMP_Fragmentation19.pcap_Flow.csv" 5790708
check "flow-based/attack/DDoS/DDoS-ICMP_Fragmentation2.pcap_Flow.csv" 7131349
check "flow-based/attack/DDoS/DDoS-ICMP_Fragmentation3.pcap_Flow.csv" 12417260
check "flow-based/attack/DDoS/DDoS-ICMP_Fragmentation4.pcap_Flow.csv" 13542159
check "flow-based/attack/DDoS/DDoS-ICMP_Fragmentation5.pcap_Flow.csv" 5671514
check "flow-based/attack/DDoS/DDoS-ICMP_Fragmentation6.pcap_Flow.csv" 5323287
check "flow-based/attack/DDoS/DDoS-ICMP_Fragmentation7.pcap_Flow.csv" 7508169
check "flow-based/attack/DDoS/DDoS-ICMP_Fragmentation8.pcap_Flow.csv" 6535461
check "flow-based/attack/DDoS/DDoS-ICMP_Fragmentation9.pcap_Flow.csv" 10913680
check "flow-based/attack/DNS_Spoofing.pcap_Flow.csv" 40603302
check "flow-based/attack/DictionaryBruteForce.pcap_Flow.csv" 1746742
check "flow-based/attack/DoS-HTTP_Flood.pcap_Flow.csv" 406182568
check "flow-based/attack/DoS-HTTP_Flood1.pcap_Flow.csv" 313851273
check "flow-based/attack/DoS-SYN_Flood.pcap_Flow.csv" 2065766424
check "flow-based/attack/DoS-SYN_Flood1.pcap_Flow.csv" 748064740
check "flow-based/attack/DoS-SYN_Flood2.pcap_Flow.csv" 1128921696
check "flow-based/attack/DoS-SYN_Flood3.pcap_Flow.csv" 1019553127
check "flow-based/attack/DoS-SYN_Flood4.pcap_Flow.csv" 1167577806
check "flow-based/attack/DoS-SYN_Flood5.pcap_Flow.csv" 970435055
check "flow-based/attack/DoS-SYN_Flood6.pcap_Flow.csv" 828250772
check "flow-based/attack/DoS-SYN_Flood7.pcap_Flow.csv" 737774415
check "flow-based/attack/DoS-UDP_Flood.pcap_Flow.csv" 523374726
check "flow-based/attack/DoS-UDP_Flood10.pcap_Flow.csv" 30445003
check "flow-based/attack/DoS-UDP_Flood11.pcap_Flow.csv" 28155820
check "flow-based/attack/DoS-UDP_Flood12.pcap_Flow.csv" 24779241
check "flow-based/attack/DoS-UDP_Flood13.pcap_Flow.csv" 29050006
check "flow-based/attack/DoS-UDP_Flood14.pcap_Flow.csv" 31889244
check "flow-based/attack/DoS-UDP_Flood15.pcap_Flow.csv" 32283925
check "flow-based/attack/DoS-UDP_Flood16.pcap_Flow.csv" 17487210
check "flow-based/attack/DoS-UDP_Flood3.pcap_Flow.csv" 325945685
check "flow-based/attack/DoS-UDP_Flood4.pcap_Flow.csv" 541307165
check "flow-based/attack/DoS-UDP_Flood5.pcap_Flow.csv" 471962732
check "flow-based/attack/DoS-UDP_Flood6.pcap_Flow.csv" 469406802
check "flow-based/attack/DoS-UDP_Flood7.pcap_Flow.csv" 294023775
check "flow-based/attack/DoS-UDP_Flood8.pcap_Flow.csv" 36249719
check "flow-based/attack/DoS-UDP_Flood9.pcap_Flow.csv" 34372458
check "flow-based/attack/MITM-ArpSpoofing.pcap_Flow.csv" 38412116
check "flow-based/attack/MITM-ArpSpoofing1.pcap_Flow.csv" 4908382
check "flow-based/attack/Mirai-greeth_flood.pcap_Flow.csv" 2697574
check "flow-based/attack/Mirai-greeth_flood1.pcap_Flow.csv" 5418260
check "flow-based/attack/Mirai-greeth_flood10.pcap_Flow.csv" 4290872
check "flow-based/attack/Mirai-greeth_flood11.pcap_Flow.csv" 4417973
check "flow-based/attack/Mirai-greeth_flood12.pcap_Flow.csv" 3450066
check "flow-based/attack/Mirai-greeth_flood13.pcap_Flow.csv" 5484242
check "flow-based/attack/Mirai-greeth_flood14.pcap_Flow.csv" 1586847
check "flow-based/attack/Mirai-greeth_flood15.pcap_Flow.csv" 1774402
check "flow-based/attack/Mirai-greeth_flood16.pcap_Flow.csv" 2348608
check "flow-based/attack/Mirai-greeth_flood17.pcap_Flow.csv" 1527807
check "flow-based/attack/Mirai-greeth_flood18.pcap_Flow.csv" 1753300
check "flow-based/attack/Mirai-greeth_flood19.pcap_Flow.csv" 1844515
check "flow-based/attack/Mirai-greeth_flood2.pcap_Flow.csv" 2093488
check "flow-based/attack/Mirai-greeth_flood20.pcap_Flow.csv" 2209649
check "flow-based/attack/Mirai-greeth_flood21.pcap_Flow.csv" 2440139
check "flow-based/attack/Mirai-greeth_flood22.pcap_Flow.csv" 3541638
check "flow-based/attack/Mirai-greeth_flood23.pcap_Flow.csv" 2479370
check "flow-based/attack/Mirai-greeth_flood24.pcap_Flow.csv" 1398318
check "flow-based/attack/Mirai-greeth_flood25.pcap_Flow.csv" 1343728
check "flow-based/attack/Mirai-greeth_flood26.pcap_Flow.csv" 3018763
check "flow-based/attack/Mirai-greeth_flood27.pcap_Flow.csv" 3961228
check "flow-based/attack/Mirai-greeth_flood28.pcap_Flow.csv" 4474428
check "flow-based/attack/Mirai-greeth_flood3.pcap_Flow.csv" 2342106
check "flow-based/attack/Mirai-greeth_flood4.pcap_Flow.csv" 4469679
check "flow-based/attack/Mirai-greeth_flood5.pcap_Flow.csv" 1995038
check "flow-based/attack/Mirai-greeth_flood6.pcap_Flow.csv" 5781554
check "flow-based/attack/Mirai-greeth_flood7.pcap_Flow.csv" 3877861
check "flow-based/attack/Mirai-greeth_flood8.pcap_Flow.csv" 2758829
check "flow-based/attack/Mirai-greeth_flood9.pcap_Flow.csv" 6169586
check "flow-based/attack/SqlInjection.pcap_Flow.csv" 3500463
check "flow-based/attack/Uploading_Attack.pcap_Flow.csv" 710764
check "flow-based/attack/VulnerabilityScan.pcap_Flow.csv" 227366191
check "flow-based/attack/XSS.pcap_Flow.csv" 1844898
check "flow-based/benign/BenignTraffic.pcap_Flow.csv" 99218013
check "flow-based/benign/BenignTraffic1.pcap_Flow.csv" 46444676
check "flow-based/benign/BenignTraffic2.pcap_Flow.csv" 50213637
check "flow-based/benign/BenignTraffic3.pcap_Flow.csv" 21396965
check "packet-based/DoS/DoS-SYN_Flood/DoS-SYN_Flood1.csv" 56128770
check "packet-based/DoS/DoS-SYN_Flood/DoS-SYN_Flood2.csv" 60171281
check "packet-based/DoS/DoS-SYN_Flood/DoS-SYN_Flood3.csv" 58504214
check "packet-based/DoS/DoS-SYN_Flood/DoS-SYN_Flood4.csv" 57781116
check "packet-based/DoS/DoS-SYN_Flood/DoS-SYN_Flood5.csv" 61036333
check "packet-based/DoS/DoS-SYN_Flood/DoS-SYN_Flood7.csv" 59912871
check "packet-based/DoS/DoS-SYN_Flood/DoS-SYN_Flood6.csv" 69080940
check "packet-based/DoS/DoS-SYN_Flood/DoS-SYN_Flood.csv" 72998781
check "packet-based/Mirai/Mirai-greip_flood/Mirai-greip_flood.csv" 169186590
check "packet-based/Mirai/Mirai-greip_flood/Mirai-greip_flood2.csv" 240349681
check "packet-based/Mirai/Mirai-greip_flood/Mirai-greip_flood4.csv" 208695466
check "packet-based/Mirai/Mirai-greip_flood/Mirai-greip_flood6.csv" 224613673
check "packet-based/Mirai/Mirai-greip_flood/Mirai-greip_flood10.csv" 218517460
check "packet-based/Mirai/Mirai-greip_flood/Mirai-greip_flood14.csv" 228221560
check "packet-based/Mirai/Mirai-greip_flood/Mirai-greip_flood8.csv" 234445076
echo "OK: $ok files, MISSING: $missing, SIZE MISMATCH: $bad"
[ "$missing" = 0 ] && [ "$bad" = 0 ] || exit 1
echo "All staged DIAD raw files present and size-checked."
