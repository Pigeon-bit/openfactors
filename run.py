#!/usr/bin/env python3
"""Entry point. Run the live pipeline: python run.py

Environment knobs:
  WSF_LIMIT=25        only process the first 25 tickers (quick smoke test)
  WSF_UNIVERSE=custom read tickers from universe.txt instead of the S&P 500
  WSF_ENABLE_13F=1    include the (slow) institutional accumulation signal
  WSF_SEC_UA="Name email@example.com"   your SEC User-Agent (please set this)
"""
from wsf.pipeline import run

if __name__ == "__main__":
    run()
