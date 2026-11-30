"""first-customer-finder — score Google Maps businesses as first customers.

Reads the CSV/JSON produced by google-maps-scraper and ranks each business
0–100 as a "first customer opportunity": businesses with no website, few
reviews and a thin online presence are the most likely to say yes to a
first SEO / website / Google Business Profile job.

Pure Python, standard library only. No browser, no API keys, no cost.
"""

__version__ = "0.1.0"
__all__ = ["__version__"]
