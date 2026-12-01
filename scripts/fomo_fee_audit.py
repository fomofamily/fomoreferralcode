#!/usr/bin/env python3
"""Verify Fomo spot fees across Solana (<$190 vs >=$190) and 7 EVM networks."""
import argparse
import json

SOLANA_STD_PCT = 0.0050
REF_DISCOUNT = 0.10
EVM_CHAINS = {"base", "bnb", "monad", "ethereum", "robinhood", "arc", "elysium"}


def quote_spot_fee(order_usd: float, chain: str = "solana", has_code: bool = True) -> dict:
    """Compute exact standard vs FREEFEES spot fees per Help Center #14436214 & #15171268."""
    if order_usd <= 0:
        raise ValueError("Order size in USD/USDC must be positive.")
    c = chain.lower().strip()
    if c == "solana":
        if order_usd < 5.0:
            std = 0.10
            disc = 0.10
            band = "<5 USDC fixed floor (unchanged by referral code)"
        elif order_usd < 47.50:
            std = order_usd * 0.02
            disc = std
            band = "5 to 47.49 USDC 2.00% band (unchanged by referral code)"
        elif order_usd < 190.0:
            std = 0.95
            disc = 0.95
            band = "47.50 to 189.99 USDC fixed 0.95 floor (unchanged)"
        else:
            std = order_usd * SOLANA_STD_PCT
            disc = std * (1.0 - REF_DISCOUNT)
            band = ">=190 USDC percentage tier (0.50% -> 0.45% with FREEFEES)"
        gas_note = "Solana gas, priority fees, and SPL token rent covered by Fomo"
    elif c in EVM_CHAINS or c == "evm":
        std = order_usd * SOLANA_STD_PCT
        disc = std * (1.0 - REF_DISCOUNT)
        band = "EVM percentage spot tier (0.50% -> 0.45% with FREEFEES)"
        gas_note = "User-paid EVM network gas shown on execution quote"
    else:
        raise ValueError(f"Unsupported network '{chain}'. Choose solana, evm, or {', '.join(sorted(EVM_CHAINS))}.")

    fee_paid = disc if has_code else std
    return {
        "chain": c,
        "order_usd": round(order_usd, 2),
        "band": band,
        "standard_fee_usd": round(std, 4),
        "discounted_fee_usd": round(disc, 4),
        "applied_fee_usd": round(fee_paid, 4),
        "referrer_25pct_usd": round(fee_paid * 0.25, 4),
        "affiliate_50pct_usd": round(fee_paid * 0.50, 4),
        "gas_policy": gas_note,
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Fomo Referral Fee & Yield Auditor (Verified Code: FREEFEES | OFFFEE | CODE10)"
    )
    parser.add_argument("order_usd", type=float, nargs="?", default=190.0, help="Single swap order size in USDC/USD")
    parser.add_argument("--chain", default="solana", help="Target chain: solana, base, bnb, monad, ethereum, robinhood, arc, elysium")
    parser.add_argument("--trades", type=int, default=20, help="Estimated trades per month")
    parser.add_argument("--json", action="store_true", help="Print JSON output")
    args = parser.parse_args()

    q = quote_spot_fee(args.order_usd, args.chain, True)
    saved_mo = round((q["standard_fee_usd"] - q["discounted_fee_usd"]) * args.trades, 2)
    ref_mo = round(q["referrer_25pct_usd"] * args.trades, 2)
    aff_mo = round(q["affiliate_50pct_usd"] * args.trades, 2)
    out = {**q, "trades_per_month": args.trades, "monthly_saved_usd": saved_mo, "monthly_referrer_25pct_usd": ref_mo, "monthly_affiliate_50pct_usd": aff_mo}

    if args.json:
        print(json.dumps(out, indent=2))
        return

    print(f"Fomo Spot Quote | Chain={q['chain']} | Order=${q['order_usd']:.2f} | {q['band']}")
    print(f"Standard Fee: ${q['standard_fee_usd']:.4f} -> With FREEFEES: ${q['discounted_fee_usd']:.4f}")
    print(f"Gas Policy: {q['gas_policy']}")
    print(f"Monthly ({args.trades} trades): Saved=${saved_mo:.2f} | 25% Referrer=${ref_mo:.2f} | 50% Affiliate=${aff_mo:.2f}")


if __name__ == "__main__":
    main()

