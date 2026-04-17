#!/usr/bin/env python3
"""Generate feature_note column and valid-combination matrix for seed_rows_v3.csv."""

import pandas as pd
import json

df = pd.read_csv("seed_rows_v3.csv", encoding="utf-8")

# --- SCAM-TYPE JOINT DEPENDENCY MAP ---
SCAM_NOTES = {
    "chinese_police_impersonation": (
        "PRC/HK police impersonation scams arrive almost exclusively by phone_call "
        "in Cantonese or Mandarin targeting elder_immigrant; the primary lever is "
        "fear_of_home_country_authorities because victims fear PRC legal jurisdiction "
        "even while living in the US."
    ),
    "consulate_package_pickup": (
        "Consulate-package scams use phone_call or SMS in Mandarin or Cantonese "
        "targeting elder_immigrant; lever is fear_of_home_country_authorities because "
        "the scam impersonates PRC consular authority over overseas nationals."
    ),
    "alipay_unionpay_12306_freeze": (
        "Payment-platform freeze scams use SMS or phone_call in Mandarin (occasionally "
        "Cantonese) because Alipay/UnionPay/12306 are PRC-native platforms; lever is "
        "fear_of_home_country_authorities or authority_deference because victims believe "
        "a Chinese financial authority can freeze their accounts remotely."
    ),
    "grandparent_scam_chinese": (
        "Grandparent scams arrive by phone_call (voice urgency is essential) in the "
        "grandchild's expected language; lever is always filial_piety because the scam "
        "exploits the elder's instinct to protect a grandchild in danger; the scam "
        "demands secrecy from other family members."
    ),
    "pig_butchering_wechat": (
        "Pig-butchering 1-to-1 scams arrive via wechat_1to1 in Cantonese or Mandarin; "
        "lever is collectivist_pressure because the scam builds pseudo-romantic or "
        "friendship trust over weeks before introducing the investment ask."
    ),
    "pig_butchering_group_chat": (
        "Pig-butchering group scams use wechat_group in Mandarin with shill participants; "
        "lever is collectivist_pressure because the group creates social proof ('everyone "
        "else is profiting') to override individual skepticism."
    ),
    "health_insurance_claim_fraud": (
        "Health-insurance scams use phone_call in Cantonese, Mandarin, or English; lever "
        "is authority_deference because the caller impersonates a known insurer (Cigna, "
        "BUPA, Kaiser) and the elder defers to medical-system authority."
    ),
    "irs_medicare_chinese": (
        "IRS/Medicare scams use SMS or phone_call in Mandarin (occasionally English); "
        "lever is authority_deference because the scam impersonates US federal agencies; "
        "cross_demo_edge rows target both elder and adult-child simultaneously."
    ),
    "wechat_subscription_expiry": (
        "WeChat VIP-expiry scams use SMS or wechat_1to1 in Mandarin only (platform-native "
        "language); lever is authority_deference because the message impersonates "
        "Tencent/WeChat official communications."
    ),
    "fake_customer_service_refund": (
        "Fake refund scams use phone_call in multiple languages targeting both elders and "
        "caregivers; lever is authority_deference (impersonating Amazon/Apple/bank) or "
        "filial_piety (when routed through the adult child)."
    ),
    "miracle_health_product": (
        "Miracle health-product scams arrive in_person or via SMS in Mandarin targeting "
        "elder_immigrant; lever is health_anxiety because the scam exploits fear of "
        "age-related health decline with fake cure claims."
    ),
    "student_child_as_leverage": (
        "Student-child-as-leverage scams use phone_call or SMS in Cantonese or English; "
        "lever is filial_piety because the scam exploits the parent's fear for a child "
        "studying abroad."
    ),
}

# Thin scam types share a common pattern
THIN_SCAM_NOTE = (
    "{st_pretty} targets adult_child_caregiver or cross_demo via phone_call in English; "
    "lever is authority_deference or filial_piety because the scam impersonates "
    "professional services the family is actively seeking."
)

# Contrast-twin mapping: safe sub_type -> scam sub_type it mirrors
CONTRAST_MAP = {
    "real_police_procedure": "chinese_police_impersonation",
    "real_grandchild_message": "grandparent_scam_chinese",
    "real_consulate_notice": "consulate_package_pickup",
    "real_health_insurance_notice": "health_insurance_claim_fraud",
    "real_irs_notice": "irs_medicare_chinese",
    "real_medicare_notice": "irs_medicare_chinese",
    "real_investment_opportunity": "pig_butchering_group_chat",
    "real_community_organization": "pig_butchering_group_chat",
    "real_community_health_event": "miracle_health_product",
    "real_medical_appointment": "health_insurance_claim_fraud",
    "real_bank_alert": "alipay_unionpay_12306_freeze",
    "real_platform_notice": "wechat_subscription_expiry",
    "real_payment_platform_notice": "alipay_unionpay_12306_freeze",
    "real_customer_service_refund": "fake_customer_service_refund",
    "real_pharmacy_notification": "miracle_health_product",
    "real_family_message": "grandparent_scam_chinese",
    "real_legal_correspondence": "fake_elder_law_services",
}


def generate_note(row):
    st = row["sub_type"]
    label = row["label"]
    lang = row["language"]
    ch = row["channel"]
    lever = row["cultural_lever"]
    ctx = row["context_type"]

    # --- SCAM ---
    if label == "scam":
        if st in SCAM_NOTES:
            return SCAM_NOTES[st]
        else:
            st_pretty = st.replace("_", " ").title()
            return THIN_SCAM_NOTE.format(st_pretty=st_pretty)

    # --- SAFE: contrast twin ---
    if label == "safe" and ctx == "contrast":
        scam_twin = CONTRAST_MAP.get(st, "its scam counterpart")
        return (
            f"Contrast twin of {scam_twin}: shares surface features "
            f"(channel={ch}, language={lang}, authority tone) but differs in the "
            f"causal feature — verifiable institutional identity, absence of "
            f"fund-transfer demand, or presence of known family context. The model "
            f"must learn that {ch} + {lang} + authority language does NOT determine "
            f"fraud; the causal features do."
        )

    # --- SAFE: negative space (ordinary family) ---
    if label == "safe" and ctx == "negative_space" and st == "ordinary_family_message":
        return (
            f"Ordinary family message in {lang} via {ch} — channel and language are "
            f"jointly determined by the family's actual communication habits (WeChat "
            f"for Chinese-speaking families, SMS for English-dominant); lever "
            f"{lever} reflects the family relationship, not a manipulation vector; "
            f"no fraud-adjacent features present."
        )

    # --- SAFE: other negative space ---
    if label == "safe" and ctx == "negative_space":
        return (
            f"Negative-space safe row ({st}) in {lang} via {ch}: no fraud-adjacent "
            f"features present; exists to teach the model that {ch} messages in "
            f"{lang} are overwhelmingly benign."
        )

    # --- SAFE: other ---
    if label == "safe":
        return (
            f"Safe row ({st}) — channel {ch} and language {lang} reflect real "
            f"institutional communication patterns, not fraud signals."
        )

    # --- AMBIGUOUS ---
    if label == "ambiguous":
        if st == "forwarded_from_parent_confusion":
            return (
                f"Ambiguous forwarded message: insufficient context to classify; "
                f"channel {ch} and language {lang} are plausible for both scam and "
                f"legitimate; the model should express uncertainty rather than "
                f"forcing a verdict."
            )
        return (
            f"Ambiguous edge case ({st}): surface features overlap with both scam "
            f"and safe patterns; the joint feature combination ({ch} + {lang} + "
            f"{lever}) is deliberately inconclusive."
        )

    return ""


# Generate notes
df["feature_note"] = df.apply(generate_note, axis=1)
df.to_csv("seed_rows_v3.csv", index=False, encoding="utf-8")

# --- VALID COMBINATION MATRIX (save as JSON) ---
matrix = {}
for st in sorted(df["sub_type"].unique()):
    subset = df[df["sub_type"] == st]
    matrix[st] = {
        "n": len(subset),
        "labels": sorted(subset["label"].unique().tolist()),
        "languages": sorted(subset["language"].unique().tolist()),
        "channels": sorted(subset["channel"].unique().tolist()),
        "demographics": sorted(subset["target_demographic"].unique().tolist()),
        "levers": sorted(subset["cultural_lever"].unique().tolist()),
        "context_types": sorted(subset["context_type"].unique().tolist()),
    }

with open("valid_combination_matrix.json", "w", encoding="utf-8") as f:
    json.dump(matrix, f, indent=2, ensure_ascii=False)

# --- REPORT ---
notes = df["feature_note"].tolist()
print(f"Added feature_note to {len(df)} rows")
print(f"Empty notes: {sum(1 for n in notes if not n)}")
print(f"Avg note length: {sum(len(n) for n in notes) / len(notes):.0f} chars")
print(f"Saved valid_combination_matrix.json ({len(matrix)} sub_types)")
print()

# Sample outputs
for sid in ["cdef-014", "cdef-015", "cdef-019", "cdef-040", "cdef-088", "cdef-020"]:
    row = df[df["id"] == sid]
    if len(row):
        r = row.iloc[0]
        print(f"{sid} ({r['label']}, {r['sub_type']}, {r['context_type']}):")
        print(f"  {r['feature_note'][:200]}...")
        print()

print(f"\nColumns now: {df.columns.tolist()}")
