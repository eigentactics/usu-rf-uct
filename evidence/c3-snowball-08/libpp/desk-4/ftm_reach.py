# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Default-sdkconfig reachability of the FTM set (libpp desk 4b). usage: ftm_reach.py ftm-graph.json OUT_JSON
Forward reachability from every referrer outside the FTM set (and the four public esp_wifi_ftm_* APIs), never
leaving a body that ESP-IDF's wifi_init.c replaces with a stub under #ifndef CONFIG_ESP_WIFI_FTM_ENABLE
(ieee80211_ftm_attach, ftm_initiator_cleanup) or that only the attach calls (ieee80211_register_ftm_timer),
and not following edges gated on a responder session (sessions are created only below the attach-registered
public_recv_action_ftm_req) or on TX descriptor bit 29 (setter not found; see README-desk-4.md).
ieee80211_ifattach (the attach's caller) and wdev_funcs_init (slot stores) are not roots."""
import json,collections,sys
G=json.load(open(sys.argv[1]))
ATTACH={'ieee80211_ftm_attach','ieee80211_register_ftm_timer','ftm_initiator_cleanup'}  # ESP-IDF strong stubs replace attach and ftm_initiator_cleanup; register_ftm_timer is called only by attach
# data gate: responder-session list is filled only by ftm_add_resp_session (attach-only); these edges need a session
SESSION_GATED={('ftm_responder_on_peer_leave','ftm_free_resp_session'),('lmac_record_txtime','wDev_ftm_record_t1t4')}
# extra edge known from guards: lmac_record_txtime -> wDev_ftm_record_t1t4 (graph has it); wDev_ftm_set_t1t4 from lmacTxFrame on descriptor bit 29
DESC_GATED={('lmacTxFrame','wDev_ftm_set_t1t4')}
fwd=collections.defaultdict(set)
for t,rs in G.items():
    for r in rs: fwd[r].add(t)
nodes=set(G)
roots=set()
for t,rs in G.items():
    for r in rs:
        if r not in nodes and r not in ('ieee80211_ifattach','wdev_funcs_init'): roots.add(r)
PUBLIC={'esp_wifi_ftm_initiate_session','esp_wifi_ftm_end_session','esp_wifi_ftm_get_report','esp_wifi_ftm_resp_set_offset'}
roots|=PUBLIC
seen=set(); pred={}
st=list(roots)
while st:
    a=st.pop()
    for b in fwd.get(a,()):
        if a in ATTACH or (a,b) in SESSION_GATED or (a,b) in DESC_GATED: continue
        if b not in seen:
            seen.add(b); pred[b]=a; st.append(b)
seen|= (PUBLIC & nodes)
def path(b):
    p=[b]
    while p[-1] in pred: p.append(pred[p[-1]])
    return ' <- '.join(p)
res={}
for n in sorted(nodes):
    res[n]=('api',path(n)) if n in seen else ('attach-only' if G[n] else 'no-ref',None)
json.dump(res,open(sys.argv[2],'w'),indent=1)
print('roots',sorted(roots))
for n,(c,p) in res.items(): print(c.ljust(12),n,'|',p or G[n])
