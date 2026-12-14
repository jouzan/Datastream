**Public HTTPS portal:** [https://dromdjiyqyr42.cloudfront.net/](https://dromdjiyqyr42.cloudfront.net/)

Public portal access is limited to USA IP addresses through AWS WAF. Existing direct EC2 URLs and engine consoles in the instructions below still require the home-IP or private-network access.

# uzan-energy-company

Energy utility demo deployed beside Chapter & Stream on the existing EC2 servers.

## Open the lab

- [Energy dashboard](http://98.85.228.148:8088/).
- [Existing bookstore](http://98.85.228.148/).
- [Flink](http://100.30.202.85:8081/): two independent running jobs, including `uzan-energy-company · live grid intelligence`.
- [Kafka UI](http://100.30.202.85:8080/): inspect the `energy.*` topics.
- [Spark history](http://100.30.202.85:18080/): energy demand and outage analysis execution.
- [Energy S3 folder](https://us-east-1.console.aws.amazon.com/s3/buckets/bookstore-717279720154?region=us-east-1&prefix=bookstore-lab/uzan-energy-company/&showversions=false).

The current EC2 public IPs can change after EC2 stop/start. Access uses the existing security group: configured client IP `68.98.232.5/32` and private `10.0.0.0/8`. No public inbound rules or additional IAM permissions were added.

## Traffic controls — the same workflow as the bookstore

The **Your control room** panel contains all controls. Choose a meter-sample rate from 5 to 100 per second, then click a scenario. Rate changes take effect when starting a scenario.

| Button | What to show |
|---|---|
| Start traffic | Individual smart-meter samples plus ten regional grid summaries every second. Demand graphs, region telemetry and Flink counters update. |
| Pause traffic | Stops the generator. The dashboard retains the most recent snapshot and explicitly labels it paused. Buffered events can finish processing. |
| Evening demand surge | Modeled demand rises above 90% of feeder capacity; Flink emits high-load alerts. |
| Storm hits West Mesa | West Mesa has 30,000 modeled homes affected and Central City 12,000. Voltage drops, simulated customer calls arrive, and storm weather events are generated periodically. |
| Outage-call spike | Five simulated calls every two generator ticks. Each creates a PostgreSQL row; Debezium captures it. Three reports in a 60-second regional window trigger a call-cluster alert. |
| Transformer overheats | Desert Springs reaches 112 °C, with 8,000 modeled homes affected. Flink checks the 95 °C threshold. |
| Meter silence | Riverbend stops contributing sampled meter readings and its regional model flags 1,000 missed heartbeats. This is a modeled silence signal, not a timer tracking one million individual sensors. |
| Report an outage | Saves an individual fictional customer report for home 250001, which travels through PostgreSQL CDC, Kafka and Flink. |
| Restore power | Runs normal telemetry again; the next grid ticks clear modeled outages, high transformer temperature, missing-meter flags and low voltage. Incident history remains visible. |
| Run Spark energy report | Reads archived grid samples from S3, ranks peak demand by region and calculates modeled MWh over observed one-second samples. Writes JSON and Parquet to S3 and updates the dashboard. |

Recommended five-minute demo: Start traffic → Evening demand surge → Storm → Outage-call spike → Transformer overheats → Restore power → Pause traffic → Run Spark energy report. Wait a few seconds after each step so the graph and incident feed capture it. For Spark, wait for an S3 batch after the events of interest. Spark summarizes only the archived samples, so its result can lag the live dashboard until another report is run.

## Scale and meaning

The `uzan_energy` PostgreSQL database contains **1,000,000 real synthetic home rows**, distributed equally across ten fictional service regions. All customer and equipment data is fictional.

The lab does **not** emit one million messages per second. It sends a configurable subset of meter samples and ten separate regional summaries representing the full population. The UI clearly labels this distinction. Regional demand, generation and outages are scenario-driven estimates. Individual meter samples are demo telemetry and are not extrapolated by Flink to infer one million actual household readings.

The map is illustrative geography. Renewable share is a scenario assumption (24% solar + 18% wind + 13% hydro). Weather is synthetic. These are demonstration rules and simplified models, not utility-grade forecasting, outage diagnosis or operational controls.

The MW gauges describe instantaneous modeled power. The Spark MWh total integrates one-second samples present in the archive, deduplicated by region and observed second. It does not count paused time or claim a complete daily/monthly energy reading.

## Deployment and separation

| Existing instance | Energy additions |
|---|---|
| `i-02f509ea87ae041fe` / `10.1.14.146` | FastAPI dashboard and simulator on port 8088; `uzan_energy` database in the existing PostgreSQL instance |
| `i-079060ba9e4d3de51` / `10.1.6.129` | Energy archive/Spark worker on internal port 8091; separate Java job in the existing Flink cluster; separate CDC connector in the existing Kafka Connect service |

Kafka topics: `energy.meters`, `energy.grid`, `energy.weather`, `energy.public.outage_reports`. Connector: `energy-cdc`. PostgreSQL slot: `energy_cdc`; publication: `energy_publication`.

Redis state uses the `energy:` prefix. Flink's event counters deduplicate within a 15-minute TTL, with bounded recent-event/incident lists. This is a lab pipeline; Redis side effects are not a transactional exactly-once sink. Kafka retention and disk limits are shared with the bookstore. The two jobs share the existing Flink TaskManager's two slots.

S3 objects are under `bookstore-lab/uzan-energy-company/`, within the already approved processing role's prefix. `raw/` holds Kafka JSONL batches, `processed/` holds Spark JSON and Parquet outputs, and `deploy/` holds source. The archive commits Kafka offsets after S3 upload; Spark deduplicates replayed records. No SSO credentials were installed on the servers. Both apps reuse the protected existing lab connection configuration.

Run one Spark report at a time for smooth demos. The energy controller defers if the bookstore report is already running. Both environments share compute, PostgreSQL, Redis, Kafka, Connect, Flink and Spark history; database/topic/key separation is logical, not security isolation or high availability.

## Operate the energy lab independently

Files are in `/opt/energy-lab` on each EC2. The original bookstore remains in `/opt/bookstore-lab`.

```bash
cd /opt/energy-lab
sudo bash energyctl.sh status
sudo bash energyctl.sh logs
sudo bash energyctl.sh stop
sudo bash energyctl.sh start
```

Stopping the energy processing service cancels only the energy Flink job and stops its worker. It leaves the bookstore and shared engines running. Stop the energy application first to pause its generator. Start the application/database host before processing.

`uzan-energy.service` is enabled at boot and depends on the bookstore's shared service. If the shared Flink JobManager is manually restarted while the energy service remains active, re-run `energyctl.sh start` on processing to resubmit the energy job. No new EC2 instances were created. EC2 and EBS costs continue according to their normal AWS billing while resources exist/run.

## Verification

`verify_energy.py` exercised actual HTTP APIs and passed all traffic scenarios, CDC capture, Flink alerts, S3 archive and the completed Spark report. It also confirmed the original bookstore API and Flink job remained available. `verification.json` contains the results. Energy traffic was left paused in normal/restored conditions.

The deployed dashboard was opened and visually checked in the browser, including the power-flow and gauge rendering. `dashboard-preview.png` is the captured compact-layout preview.
