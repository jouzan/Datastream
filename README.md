# Datastream

A standalone training cheatsheet for PostgreSQL, Apache Flink, Apache Spark, Apache Kafka, Redis and Amazon EMR, with links to three working labs and their instruction guides.

## Use the page

Download this repository and open **index.html** in a browser. The page needs no build step, JavaScript libraries or internet connection for its explanations and embedded instructions. Live portals and external source links require network access.

Each of the six concise technology cards contains a one-line history, a plain-English explanation, examples of well-known users/services, pros, cons, and three customer discovery questions. The questions explore operational risks and business impact; they do not assume the customer has those problems. Research links appear below the questions.

The three **?** buttons open the full guides inside the page. **Markdown on GitHub** opens the corresponding original `.md` file. The **Print / save PDF** button opens your browser's print dialog.

## Labs

| Lab | Portal | Instructions |
|---|---|---|
| Bookstore | [Open bookstore](https://d1zlgh1txrufsf.cloudfront.net/) | [Bookstore guide](docs/bookstore.md) |
| Energy company | [Open energy dashboard](https://dromdjiyqyr42.cloudfront.net/) | [Energy guide](docs/energy.md) |
| Trucking company | [Open Fleet HQ](https://d37ar1f16y7sz4.cloudfront.net/) | [Trucking guide](docs/trucking.md) |

The portal addresses above use HTTPS through CloudFront and AWS WAF, with public access limited to USA IP addresses. Direct EC2 addresses and engine consoles remain restricted to the existing home-IP and private-network rules. The private origin uses the existing EC2 instance; update it if that instance is replaced. Run one lab's traffic and one Spark report at a time for smooth demonstrations.

The instruction guides are copies of the guides delivered with the deployed labs. Deployment scripts, verification artifacts and server paths mentioned in those guides belong to the original lab workspace/EC2 servers; this repository is the training companion, not a full infrastructure deployment repository. No AWS credentials or lab passwords are included.

## Maintain the standalone instructions

Card text is maintained in `tools/cards.json`. After changing it, run:

```bash
python3 tools/render_cards.py
```

After editing a file in `docs/`, run:

```bash
python3 tools/embed_guides.py
```

This refreshes the embedded guide copies so **index.html** remains usable on its own, including when opened using `file://`.

For an HTTP preview:

```bash
python3 -m http.server 8765 --bind 127.0.0.1
```

Then open [the local page](http://127.0.0.1:8765/).

Public project histories and company use cases are linked in each card. Examples describe documented use, not endorsements. The lab-specific uses are distinct from the tools' broader capabilities: Spark can stream and Flink can process batch data; these labs deliberately use Spark for batch reports and Flink for live processing.

Sources checked December 13, 2026.

Amazon EMR is included for explanation only. The deployed labs run Spark directly on EC2; no EMR cluster or serverless application was created. Redis is used by all three deployed dashboards.
