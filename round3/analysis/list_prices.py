#!/usr/bin/env python3
"""List prices of every modelled charge in the region of the price model (US East, N. Virginia) and in the region of the live measurements
(US East, Ohio) (R2-Min-16). Reads AWS's public price list; no account is used.    python list_prices.py <out.csv>"""
import csv
import json
import sys
import urllib.request

KEEP = {"AWSLambda": ("Lambda-GB-Second", "Lambda-Provisioned-Concurrency", "Lambda-Provisioned-GB-Second", "Request"),
        "AmazonStates": ("StepFunctions-GB-Second", "StepFunctions-Request", "StateTransition")}
MODEL = {("AWSLambda", "Lambda-GB-Second", "0"): 1.66667e-5, ("AWSLambda", "Lambda-Provisioned-Concurrency", "0"): 4.1667e-6,
         ("AWSLambda", "Lambda-Provisioned-GB-Second", "0"): 9.7222e-6, ("AWSLambda", "Request", "0"): 2e-7}


def prices(service, region):
    url = f"https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/{service}/current/{region}/index.json"
    d = json.load(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "price-check/1.0"}), timeout=120))
    out = {}
    for sku, p in d["products"].items():
        u = p["attributes"].get("usagetype", "").replace("USE2-", "").replace("USE1-", "")
        if u in KEEP[service]:
            for t in d["terms"]["OnDemand"].get(sku, {}).values():
                for x in t["priceDimensions"].values():
                    out[(service, u, x["beginRange"])] = (x["unit"], float(x["pricePerUnit"]["USD"]))
    return out, d["publicationDate"]


if __name__ == "__main__":
    rows = []
    for s in KEEP:
        (a, when), (b, _) = prices(s, "us-east-1"), prices(s, "us-east-2")
        for k in sorted(set(a) | set(b)):
            rows.append([*k, a[k][0], a[k][1], b[k][1], a[k][1] == b[k][1], MODEL.get(k, ""), when])
    with open(sys.argv[1], "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["service", "usage_type", "tier_from", "unit", "us_east_1_n_virginia_usd", "us_east_2_ohio_usd", "identical", "price_in_the_model_usd", "price_list_published"])
        w.writerows(rows)
    for r in rows:
        print(*r)
    if not all(r[6] for r in rows) or any(r[7] != "" and r[7] != r[4] for r in rows):
        raise SystemExit("prices differ between the regions or from the model")
