**Public HTTPS portal:** [https://d37ar1f16y7sz4.cloudfront.net/](https://d37ar1f16y7sz4.cloudfront.net/)

Public portal access is limited to USA IP addresses through AWS WAF. Existing direct EC2 URLs and engine consoles in the instructions below still require the home-IP or private-network access.

# Uzan Cold Chain — refrigerated trucking lab

## Open the lab

- [Fleet HQ dashboard](http://98.85.228.148:8089/).
- [Bookstore](http://98.85.228.148/).
- [Energy company](http://98.85.228.148:8088/).
- [Flink](http://100.30.202.85:8081/): `uzan-cold-chain · fleet safety and refrigeration`.
- [Kafka UI](http://100.30.202.85:8080/): `fleet.telemetry` and its consumer groups.
- [Spark history](http://100.30.202.85:18080/): completed fleet safety report.
- [Fleet S3 prefix](https://us-east-1.console.aws.amazon.com/s3/buckets/bookstore-717279720154?region=us-east-1&prefix=bookstore-lab/uzan-cold-chain/&showversions=false).

These links use the current EC2 public addresses, which can change after stop/start. The existing security-group rules still apply; no public inbound rules were added.

## Five-minute demo

1. Open Fleet HQ and click **Start fleet traffic**. Within approximately five seconds all 1,000 trucks have reported. The default is one combined GPS, speed and temperature message per truck every five seconds, approximately 200 messages/second total.
2. Click a map marker or choose a truck ID in **Scenario truck** and click **Inspect truck**. Its driver, route, position, speed and temperature graphs appear. Overlapping markers are grouped; use Zoom +/− around the selected truck to inspect a corridor.
3. Use a truck that has no recent speeding incidents. Click **First speeding incident**. The trail shows 1 / 2. It should not create a repeat-speeding alert. Continued fast readings during the same episode still count as one incident.
4. After the first incident appears, click **Second speeding incident**. The simulator sends a normal-speed reading before the new speeding episode. Flink remembers two distinct incidents within the 15-minute window and creates the HQ alert.
5. Click **Fridge too cold**. The immediate reading appears in the truck graph and the low-temperature KPI. After at least ten observed seconds below the truck's minimum, the cold alert appears.
6. Click **GPS signal lost**. The map retains the last known position. After at least 15 observed seconds without a valid fix, Flink creates a GPS alert.
7. Click **Restore selected truck**. Current speed, temperature and GPS return to normal. The incident trail and alert history stay visible.
8. Click **Pause traffic**, wait for S3 archival, then **Run Spark fleet report**. The batch report ranks trucks by speeding incidents and shows low-temperature and GPS-loss samples. Inspect its execution in Spark history and JSON/Parquet output in S3.

The two speeding buttons each create one episode; their labels guide the walkthrough rather than forcing an arbitrary first/second count. Truck 997 was used for installation tests and has historical incidents. For a fresh demonstration, use truck 1 or another truck without recent incidents. The window naturally expires after 15 minutes of event time as new readings arrive.

Overrides are temporary: speeding lasts about 20 seconds, fridge/GPS overrides up to 120 seconds, and restore overrides 15 seconds. Keep traffic running for duration-based alert tests. A paused simulator cannot supply new observations to confirm that a condition persisted.

## Dashboard

- Live map of fictional US route corridors, clustered truck markers, zoom controls and truck selection.
- Current fleet reporting, speeding, low-temperature and missing-GPS counts.
- Searchable, paginated roster of all observed trucks.
- Selected truck's driver, cargo, route, last position and two historical graphs.
- Threshold configuration for each truck, saved in PostgreSQL and carried in subsequent sensor readings.
- HQ alert history and a distinct speeding-episode trail.
- On-demand Spark report, S3 archive progress and engine links.

Map routes and marker movement are illustrative synthetic telemetry, not road navigation or physically calibrated travel simulation. No map-tile API or external location service is needed. Driver identities and all trips are fictional.

## Rules

Each truck has a configurable speed limit and minimum fridge temperature. Initial demo values are 65 mph and 2 °C for fictional chilled cargo; they are not real transportation or cargo-storage guidance.

The Flink job uses keyed state **per truck**:

- A speeding episode starts when speed crosses from at/below the limit to above it.
- The first episode is counted but does not produce the repeated-speeding alert.
- Two separate episodes within 15 minutes produce a repeat-speeding alert. A normal reading must separate the episodes. The alert is throttled per truck for 15 minutes.
- Low temperature must persist for at least ten seconds across received observations before alerting. A normal temperature resets this state.
- Invalid GPS retains the last valid coordinates and alerts after at least 15 observed seconds without a fix. Restoring GPS clears its active state.

Flink checkpoints its keyed state every ten seconds for automatic failure recovery. Dashboard snapshots and recent history are held in Redis. This lab is not a production safety system: event ordering follows the single Kafka partition, external Redis side effects are not an exactly-once transactional sink, and sink deduplication has a five-minute TTL. Manual cancellation/re-submission without a savepoint replays retained Kafka data and reconstructs state; historical events may reappear in counters/feeds. Use **Pause traffic** between demos to retain the running job's incident memory.

## Infrastructure

No new EC2 instances or instance resizing were needed.

| Existing host | Fleet additions |
|---|---|
| `i-02f509ea87ae041fe` / `10.1.14.146` | Fleet dashboard/API/simulator on port 8089; `uzan_fleet` database containing 1,000 trucks and driver assignments in the existing PostgreSQL instance |
| `i-079060ba9e4d3de51` / `10.1.6.129` | Additional 1.5 GiB Flink TaskManager with one slot, separate fleet stream job, archive/Spark controller on internal port 8092 |

The fleet uses the existing Kafka broker, Flink JobManager, Redis, PostgreSQL, Spark history service and bucket. The database, topic (`fleet.telemetry`), consumer groups and Redis `fleet:` keys are separate from the other demos. Separation is logical, not a security boundary or high-availability design.

```text
1,000 simulated trucks → Kafka fleet.telemetry → keyed Flink rules → Redis → Fleet HQ HTTP API
                                     ↓ independent archive consumer
                      S3 raw JSONL → on-demand Spark → S3 JSON/Parquet + Redis report
```

Unlike customer-outage reports in the energy demo, telemetry here is sent directly by the simulator to Kafka; it does not first pass through PostgreSQL CDC. PostgreSQL holds the truck catalog and thresholds.

All S3 objects are under `bookstore-lab/uzan-cold-chain/`: `raw/`, `processed/` and `deploy/`. The already approved instance role covers this prefix, so no extra IAM permissions were required. SSO credentials were not installed on either host. The application reuses the protected existing `/opt/bookstore-lab/.env` connection configuration.

The archive uploads batches approximately every two seconds while records are available, committing Kafka offsets only after S3 acceptance. Replays can repeat records across files; Spark deduplicates telemetry IDs. The Spark report analyzes archived files uploaded during the last 24 hours and counts normal-to-speeding transitions in that data. This batch count is distinct from the live rolling 15-minute alert rule. Only archived observations are analyzed; allow upload lag before running a report.

## Resource use and operating workflow

The pre-deployment check showed approximately 14 GiB available on the application host and 10.7 GiB available on processing, with low CPU use. An additional Flink slot was needed, rather than a larger EC2 instance. Container resource limits cap the new worker and application.

For demonstrations, run **one lab's traffic at a time and one Spark report at a time**. Pause traffic in the previous lab before switching. Idle dashboards and stream jobs may remain running. The fleet controller defers its Spark report if the bookstore or energy report is already running.

Files are under `/opt/fleet-lab` on both servers:

```bash
cd /opt/fleet-lab
sudo bash fleetctl.sh status
sudo bash fleetctl.sh logs
sudo bash fleetctl.sh stop
sudo bash fleetctl.sh start
```

Stopping on the app host pauses the generator and stops its app container. Stopping on processing cancels only the fleet job and stops its extra TaskManager and archive worker; the shared engines and other labs stay up. Startup is enabled via `uzan-fleet.service`, which depends on the shared bookstore service. If the shared JobManager is manually restarted, run `fleetctl.sh start` on processing to resubmit the fleet job.

Stopping containers does not stop EC2 compute billing. EC2 public IPs may change after stopping and starting instances; update public links/configuration accordingly. All persistent Docker volumes remain on the existing EBS disks.

## Verification

`verify_fleet.py` uses real HTTP requests to verify all 1,000 trucks, first/second speeding behavior, sustained low temperature, GPS loss, recovery, historical graph data, S3 archival, and Spark reports. It also verifies that the bookstore and energy stream jobs remain running. The captured results are in `verification.json`.

The deployment test passed every scenario: all 1,000 trucks, distinct speeding episodes (including no duplicate incident from repeated fast readings), sustained low temperature, GPS loss with retained coordinates, recovery, selected-truck history, S3 upload, and a completed Spark report covering all trucks. Three expected alerts were produced for test truck 997. Traffic was paused after testing and that truck was restored. The report analyzed 10,607 readings. After installation, processing still had approximately 10 GiB available; the EC2 sizes were unchanged. The dashboard was visually checked in the browser; `dashboard-preview.png` shows the map and summary cards.
