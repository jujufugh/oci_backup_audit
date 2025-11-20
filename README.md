# OCI Audit Log Downloader

A Python script to download Oracle Cloud Infrastructure (OCI) Audit logs and save them as CSV files with recursive parsing of nested JSON data.

## Features

- ✅ **Multiple Authentication Methods**: Support for OCI CLI config file or API key authentication
- ✅ **Date Range Filtering**: Download audit logs for specific time periods
- ✅ **Region Specific**: Query logs from specific OCI regions
- ✅ **Recursive Data Parsing**: Automatically flatten nested JSON structures into CSV columns
- ✅ **Pagination Support**: Automatically handles pagination for large result sets
- ✅ **Date-based Filenames**: Output files include region and date range in filename

## Prerequisites

- Python 3.6 or higher
- OCI CLI configuration or API key credentials
- Appropriate OCI IAM permissions to read audit logs

## Installation

1. Clone this repository:
```bash
git clone <repository-url>
cd oci_backup_audit
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

## OCI Configuration

### Option 1: Using OCI CLI Config File (Recommended)

1. Install and configure OCI CLI:
```bash
pip install oci-cli
oci setup config
```

2. This creates a config file at `~/.oci/config` with the following structure:
```ini
[DEFAULT]
user=ocid1.user.oc1..xxxxxx
fingerprint=xx:xx:xx:xx:xx:xx:xx:xx:xx:xx:xx:xx:xx:xx:xx:xx
tenancy=ocid1.tenancy.oc1..xxxxxx
region=us-ashburn-1
key_file=~/.oci/oci_api_key.pem
```

### Option 2: Using API Key

The script automatically uses the OCI config file. Make sure your API key is properly configured in the OCI config file.

## Usage

### Basic Usage

```bash
python oci_audit_downloader.py \
  --start-date 2024-01-01 \
  --end-date 2024-01-31 \
  --compartment-id ocid1.compartment.oc1..xxxxxx \
  --region us-ashburn-1
```

### Advanced Usage

#### Use a specific config file and profile:
```bash
python oci_audit_downloader.py \
  --config ~/.oci/custom_config \
  --profile PRODUCTION \
  --start-date 2024-01-01 \
  --end-date 2024-01-31 \
  --compartment-id ocid1.compartment.oc1..xxxxxx \
  --region us-phoenix-1
```

#### Specify custom output directory:
```bash
python oci_audit_downloader.py \
  --start-date 2024-01-01 \
  --end-date 2024-01-31 \
  --compartment-id ocid1.compartment.oc1..xxxxxx \
  --region us-ashburn-1 \
  --output-dir /path/to/output
```

#### Download logs for multiple regions (run separately):
```bash
# US Ashburn
python oci_audit_downloader.py \
  --start-date 2024-01-01 \
  --end-date 2024-01-31 \
  --compartment-id ocid1.compartment.oc1..xxxxxx \
  --region us-ashburn-1

# US Phoenix
python oci_audit_downloader.py \
  --start-date 2024-01-01 \
  --end-date 2024-01-31 \
  --compartment-id ocid1.compartment.oc1..xxxxxx \
  --region us-phoenix-1
```

## Command Line Arguments

| Argument | Required | Description | Example |
|----------|----------|-------------|---------|
| `--config` | No | Path to OCI config file | `~/.oci/config` |
| `--profile` | No | Profile name in config file | `DEFAULT` |
| `--region` | Yes | OCI region to query | `us-ashburn-1` |
| `--start-date` | Yes | Start date for logs (YYYY-MM-DD) | `2024-01-01` |
| `--end-date` | Yes | End date for logs (YYYY-MM-DD) | `2024-01-31` |
| `--compartment-id` | Yes | OCI Compartment OCID | `ocid1.compartment.oc1..xxxxxx` |
| `--output-dir` | No | Output directory for CSV files | `./output` |

## Output

The script generates CSV files with the following naming convention:

```
oci_audit_logs_{region}_{start_date}_to_{end_date}.csv
```

Example:
```
oci_audit_logs_us_ashburn_1_20240101_to_20240131.csv
```

### CSV Structure

The CSV file contains all audit log fields flattened into columns. Nested JSON structures are recursively parsed with keys joined by underscores.

Example columns:
- `event_name`
- `event_time`
- `request_action`
- `request_headers_user_agent`
- `request_resource_compartment_id`
- `response_status`
- `identity_principal_name`
- And many more...

## How It Works

### 1. Authentication
The script loads OCI credentials from the config file (default: `~/.oci/config`) and validates them.

### 2. Query Audit Logs
Uses the OCI Audit API to query logs for the specified:
- Date range (start_date to end_date)
- Region
- Compartment ID

### 3. Recursive Parsing
The script recursively flattens nested JSON structures:
- Nested dictionaries become flattened keys with underscores
- Lists of objects are indexed and flattened
- Simple lists are converted to comma-separated strings

### 4. CSV Export
All flattened data is written to a CSV file with:
- Date-based filename
- All unique columns across all events
- Sorted column order for consistency

## IAM Permissions Required

The user/principal running this script needs the following OCI IAM permissions:

```
Allow group AuditReaders to read audit-events in tenancy
```

Or in a specific compartment:
```
Allow group AuditReaders to read audit-events in compartment <compartment-name>
```

## Troubleshooting

### Error: "OCI SDK not installed"
```bash
pip install oci
```

### Error: "Error loading OCI configuration"
- Verify your config file exists at `~/.oci/config`
- Check that the profile name is correct
- Ensure the API key file path is valid and the key is readable

### Error: "ServiceError"
- Verify your compartment OCID is correct
- Check that you have proper IAM permissions
- Ensure the region name is valid

### No events returned
- Verify the date range contains audit events
- Check that the compartment ID is correct
- Ensure audit logs are enabled for your tenancy

## Examples

### Example 1: Download Last Month's Logs
```bash
python oci_audit_downloader.py \
  --start-date 2024-11-01 \
  --end-date 2024-11-30 \
  --compartment-id ocid1.tenancy.oc1..aaaaaaaXXXXXXXXXX \
  --region us-ashburn-1
```

### Example 2: Download Specific Week
```bash
python oci_audit_downloader.py \
  --start-date 2024-11-15 \
  --end-date 2024-11-22 \
  --compartment-id ocid1.tenancy.oc1..aaaaaaaXXXXXXXXXX \
  --region eu-frankfurt-1
```

### Example 3: Using Custom Profile
```bash
python oci_audit_downloader.py \
  --profile PROD_ACCOUNT \
  --start-date 2024-01-01 \
  --end-date 2024-12-31 \
  --compartment-id ocid1.compartment.oc1..aaaaaaaXXXXXXXXXX \
  --region ap-tokyo-1 \
  --output-dir /data/audit_logs
```

## Finding Your Compartment ID

You can find your compartment OCID using:

```bash
# List all compartments
oci iam compartment list --all

# Or use tenancy OCID for root compartment
oci iam tenancy get --tenancy-id <tenancy-ocid>
```

Alternatively, you can find it in the OCI Console:
1. Navigate to Identity & Security > Compartments
2. Click on the compartment name
3. Copy the OCID

## Common OCI Regions

- `us-ashburn-1` - US East (Ashburn)
- `us-phoenix-1` - US West (Phoenix)
- `eu-frankfurt-1` - Germany Central (Frankfurt)
- `eu-zurich-1` - Switzerland North (Zurich)
- `uk-london-1` - UK South (London)
- `ap-tokyo-1` - Japan East (Tokyo)
- `ap-seoul-1` - South Korea Central (Seoul)
- `ap-sydney-1` - Australia East (Sydney)

## License

See LICENSE file for details.

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## Support

For issues and questions:
1. Check the Troubleshooting section above
2. Review OCI Audit documentation: https://docs.oracle.com/en-us/iaas/Content/Audit/home.htm
3. Open an issue in this repository
