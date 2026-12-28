# Strata

Three rock descriptions have only one retained word in common. Open the sample set, compare notes and follow the row for *rain*. The matrix sorts by the number of distinct notes that contain a word, then its total frequency and its spelling. A repeated file gets its own column and only one vote.

## Try it

Start in a new Python 3.12 virtual environment.

```sh
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python web.py
```

Open http://127.0.0.1:5083. Select **Load sample notes** and **Compare notes**. Click a filename to see its own lists and ordered sentence lengths. The chart shows up to sixty sentences, while the statistics use every sentence.

- Upload 1–5 fictional UTF-8 text files up to 128 KiB each. Select vocabulary, openings, lengths or any combination. A word over 96 characters or a compressed result over 58,000 bytes is rejected.
- In **Survey**, select **Refresh survey** to rebuild the analytical tables. **Reload** shows the last snapshot. A clean trial with the three sample files gives 31 words in eight sentences. Two copies of `Wind lifts red dust. Wind clears.` bring this to 37 words in ten sentences.
- The local store is private to one process and resets on exit. Set the environment variable STRATA_SECONDS to 30 before starting the server for a short local test. The default local interval is 28,800 seconds.

## Reproduce the tests

```sh
python benchmark.py
python -m pip install playwright
python -m playwright install chromium
python trial.py
```

The benchmark starts an independent server, checks seven choices and four invalid requests, times a single miss and five renamed repeats, then alternates three individual calls and a three-file batch. The browser trial starts a fresh server, records a manual and scheduled refresh and tests narrow layouts. Results go to the ignored runs directory.

To repeat on a dedicated test deployment, pass the output directory and the HTTPS site to trial.py. It needs an empty survey, the two-minute test schedule and enough time before the next run for manual publication. Then run `python benchmark.py SITE OUTPUT UNIQUE_LABEL`. Use a different alphanumeric label each time. This creates persistent fictional records. The later survey can change after the video was recorded.

## Data path

| Endpoint | Behaviour |
| --- | --- |
| GET /examples | The three field notes |
| POST /read | Repeated multipart note files and view fields from terms, starts and lengths |
| GET /survey | Reporting interface |
| POST /refresh | Manual refresh with JSON `{"refresh":true}` |
| GET /report | Read the published DuckDB snapshot without refreshing |
| GET /health | Store implementation, schedule and build fingerprint |

Each original file digest addresses a row in Readings. The partition is r1- followed by the final two hexadecimal characters. The row key is the full SHA-256. A conditional work ticket expires after 75 seconds. A caller waits up to 12 seconds and can retry later. An abandoned ticket can cause computation to repeat. Use a new partition prefix and snapshot name for new reading rules. The publisher checks for lost rows and builds a full DuckDB database, with counts for all terms, not just those on screen. A blob version check prevents stale writes. Only a small corpus is suitable for full replacement.

## Azure alternative

The coursework requires Google Cloud for A4–A6 and actual Google Cloud billing in A7. This configuration targets Azure. Azure Table Storage is the cloud-native database. The embedded analytical database is a DuckDB file in private Blob Storage. It does not implement a managed BigQuery warehouse.

Deploy only to an authorised dedicated subscription. The target needs an allowed Flex region, registration of Microsoft.Web, Microsoft.Storage and Microsoft.ManagedIdentity, and rights to create scoped role assignments. Use an authenticated Azure CLI, Terraform 1.9 or later in the 1.x series and Python available as python. Keep the working directory and Terraform state private.

```sh
az account show --query "{name:name,id:id}"
cd infra
export TF_VAR_subscription="$(az account show --query id -o tsv)"
export TF_VAR_tenant="$(az account show --query tenantId -o tsv)"
export TF_VAR_region=spaincentral
export TF_VAR_group=rg-strata-study
terraform init
terraform workspace new survey
terraform fmt -recursive -check
terraform validate
terraform test
terraform plan -out=review.tfplan
terraform apply review.tfplan
terraform output -raw url
```

The two tests in schema.tftest.hcl plan against a mock Azure provider and do not create resources. The commands assume a POSIX shell. Set the region to a permitted location. Select the existing survey workspace on subsequent runs. The station module provides private containers, a table, an identity and its data roles. The host uses its system identity for timer coordination. ship.py verifies the planned file set, handles empty host connection settings, requests a remote Linux build and checks health and reporting. The publisher creates the schema when it builds a snapshot.

For a controlled timer test set TF_VAR_schedule to `0 */2 * * * *` before planning. Remove the override and apply the reviewed update afterwards. The default runs at 00:00, 08:00 and 16:00 UTC. Verify the response from /health. Review `terraform plan -destroy` in the original private workspace. Use `terraform destroy` only when ready to remove the group and all data.

## Boundaries and attribution

Anyone can submit data or trigger a survey refresh in this demonstration. Never use personal or confidential material. Filenames, digests, metadata and word counts persist. Counts can reveal parts of short texts. A production service needs authentication, throttling, a retention policy and spending limits. Cloud usage may incur charges.

The exclusion list follows Andrew Crossan, COMM034 Coursework 2026, Figure 1. Generative AI contributed substantially to design, implementation, tests, original artwork, documentation and the demonstration. Deployment packaging and evidence checks adapt a shared Terraform and CLI workflow.
