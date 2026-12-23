from vic import scores as S
def test_exominer_match(tmp_path):
    (tmp_path / "exominerplusplus_catalog_unk_x.csv").write_text("# c\nTCE ID,TIC ID,ExoMiner Score,Orbital Period [day],Transit Duration [hour],Transit Epoch [BTJD],MES\n7-1-S1,7,0.9,5.0,3.0,1325.0,12\n7-1-S2,7,0.2,5.001,3.0,1350.01,20\n7-2-S2,7,0.8,9.0,3.0,1350,30\n")
    (tmp_path / "exominerplusplus_catalog_labeled_x.csv").write_text("uid,target_id,label,tce_period,tce_duration,tce_time0bk,tce_max_mult_ev,score\n8-1,8,KP,3.0,0.1,1300,50,0.99\n")
    d = S.exominer(tmp_path); m = S.match(d[7], 5.0, 2000.0, 0.12); assert m["run"] == "7-1-S2" and m["score"] == 0.2
    assert S.match(d[7], 5.0, 2002.5, 0.12) is None and S.match(d[7], 4.0, 2000, 0.1) is None and d[8][0]["label"] == "KP"

def test_dr4_verdict():
    from vic import gaia_dr4 as G
    d = lambda *o, **k: {**{t: [] for t in G.TABLES}, "nss_two_body_orbit": [dict(period=str(x)) for x in o], **k}
    assert G.verdict(d(5.0), 5.001) == "orbit at P" and G.verdict(d(10.0), 5.0) == "orbit at 2P" and G.verdict(d(), 5.0) is None
    assert G.verdict(d(566.0), 5.0) == "nss_two_body_orbit" and G.verdict(d(nss_acceleration_astro=[{}]), 5.0) == "nss_acceleration_astro"

def test_dr4_companion_mass():
    from vic import gaia_dr4 as G
    assert abs(G.companion_mass(365.25, 0.02984 * 0.1, 0, 1.0) / 1e-4 - 1) < 0.02          # 0.1 Jupiter masses at 1 au: about 3 m/s
    d = lambda K, m="1.0": {**{t: [] for t in G.TABLES}, "ap_xp": [dict(mass_flame=m)], "nss_two_body_orbit": [dict(period="5.0", semi_amplitude_primary=str(K))]}
    assert G.verdict(d(40), 5.0) == "star at P" and G.verdict(d(40), 2.5) == "star at 2P" and G.verdict(d(2), 5.0) == "orbit at P"
