**Public HTTPS portal:** [https://d1zlgh1txrufsf.cloudfront.net/](https://d1zlgh1txrufsf.cloudfront.net/)

Public portal access is limited to USA IP addresses through AWS WAF. Existing direct EC2 URLs and engine consoles in the instructions below still require the home-IP or private-network access.

# Chapter & Stream — two-server bookstore lab

Region: `us-east-1` · Account: `717279720154`

| Host | Instance | Private IP | Services |
|---|---|---|---|
| Bookstore | `i-02f509ea87ae041fe` | `10.1.14.146` | Storefront, dashboard, FastAPI, PostgreSQL 16, Redis 7 |
| Processing | `i-079060ba9e4d3de51` | `10.1.6.129` | Kafka 3.9, Debezium 2.7, Flink 1.20, Spark 3.5, S3 archive worker |

## Links

- [Bookstore and live dashboard](http://98.85.228.148/): use the Bookstore and Live dashboard tabs.
- [Flink Web UI](http://100.30.202.85:8081): running job, task graph, checkpoints and exceptions.
- [Kafka UI](http://100.30.202.85:8080): topics, records, consumer groups and CDC connector.
- [Spark history](http://100.30.202.85:18080): completed batch executions, SQL plans, stages and tasks.
- [S3 lab objects](https://us-east-1.console.aws.amazon.com/s3/buckets/bookstore-717279720154?region=us-east-1&prefix=bookstore-lab/&showversions=false).

These are the current EC2 public IPs, not Elastic IPs. They may change after an EC2 stop/start. Update `PROCESS_PUBLIC` in `/opt/bookstore-lab/.env` on both hosts if the processing IP changes, then recreate the app. Private addresses remain the service connection endpoints.

The existing security group restricts incoming traffic to `68.98.232.5/32` and `10.0.0.0/8`. No internet-wide inbound rule was added. If your client address changes, the current links may be inaccessible until its access rule is updated. Technical UIs and the demo website use HTTP; the dataset is fictional.

## Five-minute walkthrough

1. Open the dashboard. Confirm **Pipeline live** and the running CDC/Flink status.
2. Open the Bookstore tab and buy a book. Return to the dashboard: PostgreSQL's order count and the latest checkout update, followed by Flink's order count and event feed.
3. Click **Start traffic · 1/sec**, then **Sales spike · 5/sec**. Watch transactions, page views and streaming activity. Use **Pause traffic** to end the generator.
4. Click **Trigger low stock**. Book 1 becomes stock 3 in PostgreSQL; its Debezium event passes through Kafka and Flink produces a low-stock alert. Use **Restock** to replenish inventory.
5. Click **Suspicious orders** for a few seconds, then **Pause traffic**. Flink flags orders above $1,000.
6. Wait for a recent S3 archive batch, then click **Run Spark report**. The status changes to running, then completed. The top books appear in Batch insights. Inspect the Spark history page and S3's `processed/` prefix for the JSON and Parquet results.

Seed data: 60 books, 1,000 customers, 2,000 orders. Interactive checkouts and the generator add real PostgreSQL rows. All names, addresses and transactions are synthetic.

## Data flow

```text
Bookstore checkout → PostgreSQL orders/books
                           ↓ logical replication
                       Debezium CDC → Kafka → Flink → Redis → dashboard
Bookstore page views ────────────────────↑
                                        ↓ archive consumer
                                   S3 raw JSONL
                                        ↓ on-demand Spark batch
                              S3 JSON/Parquet + Redis report cache
```

- Kafka topics: `bookstore.public.orders`, `bookstore.public.books`, `bookstore.clicks`.
- Kafka retains demo records for 24 hours, capped at 1 GiB per partition.
- PostgreSQL replication slot: `bookstore_cdc`; publication: `bookstore_publication`. Retained slot WAL is capped at 2 GiB. If processing stays offline long enough to invalidate the slot, the connector will need an intentional re-snapshot.
- Flink uses one source task and a Redis sink, with 10-second checkpoints. Redis updates deduplicate order/event identities to avoid counting replayed events twice within seven days. This is a lab pipeline, not an end-to-end exactly-once financial ledger.
- S3 archive commits Kafka offsets after successful upload. Crash recovery can repeat events across batches; Spark deduplicates orders by order ID.
- Spark runs a genuine local two-core Spark execution on the processing EC2, triggered on demand. It reads S3 archive files and joins orders to PostgreSQL's catalog. Recommendations are popularity rankings, not a trained ML model.
- Checkpoints, PostgreSQL data, Kafka logs, Redis AOF and Spark history are stored in Docker named volumes on each host's existing EBS disk. This single-host-per-tier lab has no high availability.

## S3 and credentials

Bucket: `bookstore-717279720154`. Everything created by the lab is under `bookstore-lab/`:

- `deploy/`: credential-free source package.
- `raw/date=YYYY-MM-DD/`: archived Kafka records as JSONL.
- `processed/<run>/`: Spark report JSON and Parquet.

The processing EC2 uses the approved `BookstoreLabProcessing` instance role. Its S3 policy allows list/read/write within the lab prefix, with no delete permission. Temporary SSO credentials are not installed on either server. PostgreSQL, Redis and the internal Spark controller use randomly generated lab secrets in root-readable `/opt/bookstore-lab/.env` (mode 600).

## Start, stop and inspect

Connect using AWS Systems Manager Session Manager. All files are in `/opt/bookstore-lab` on both servers.

```bash
cd /opt/bookstore-lab
sudo bash labctl.sh status
sudo bash labctl.sh logs
sudo bash labctl.sh stop
sudo bash labctl.sh start
```

Start the bookstore host first, then processing. `labctl.sh start` on processing also checks the CDC connector and submits the Flink job if it is absent. The `bookstore-lab.service` systemd unit enables this startup sequence on boot. Allow PostgreSQL on the other host to become ready before processing startup.

Stopping containers leaves the EC2 instances running. Stop the EC2 instances through AWS when the lab is not needed to stop compute billing; EBS storage charges continue. Named volumes retain data across container stop/start. Do not run `docker compose down -v` unless you intentionally want to delete the lab data.

Useful processing diagnostics:

```bash
sudo docker compose -f processing.compose.yml ps
sudo docker compose -f processing.compose.yml logs --tail=80 connect taskmanager
sudo docker compose -f processing.compose.yml exec worker tail -n 80 /data/spark-last.log
curl http://127.0.0.1:8083/connectors/bookstore-cdc/status
curl http://127.0.0.1:8081/jobs/overview
```

## Verified deployment

The live integration test passed on December 13, 2026. It verified CDC and Flink tasks, checkouts and page views, low-stock and suspicious-order alerts, S3 archival, and a completed Spark JSON/Parquet report. After testing there were 2,012 orders; Flink matched PostgreSQL at $139,411.50. Traffic was left paused. See `verification.json` for the captured results and `verify_lab.py` for the repeatable test. The browser preview was blocked by the client, so visual browser QA could not be completed; the HTTP APIs and engine endpoints were verified directly.
