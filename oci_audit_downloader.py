#!/usr/bin/env python3
"""
OCI Audit Log Downloader
This script downloads OCI Audit logs for a specified time period and region,
then saves them to CSV files with recursive parsing of nested JSON data.
"""

import argparse
import csv
import json
import os
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
import sys

try:
    import oci
    from oci.config import from_file, validate_config
    from oci.audit import AuditClient
    from oci.audit.models import ListEventsRequest
except ImportError:
    print("Error: OCI SDK not installed. Please run: pip install oci")
    sys.exit(1)


class OCIAuditDownloader:
    """Class to handle OCI Audit log downloading and CSV conversion."""

    def __init__(self, config_file: str = None, profile: str = "DEFAULT",
                 region: str = None, api_key: bool = False):
        """
        Initialize OCI Audit Downloader.

        Args:
            config_file: Path to OCI config file (default: ~/.oci/config)
            profile: Profile name in config file (default: DEFAULT)
            region: OCI region to query
            api_key: Whether to use API key authentication
        """
        self.config_file = config_file or os.path.expanduser("~/.oci/config")
        self.profile = profile
        self.region = region

        # Load OCI configuration
        self.config = self._load_config()

        # Override region if specified
        if self.region:
            self.config['region'] = self.region

        # Initialize Audit client
        self.audit_client = AuditClient(self.config)

    def _load_config(self) -> Dict:
        """Load OCI configuration from file."""
        try:
            config = from_file(file_location=self.config_file, profile_name=self.profile)
            validate_config(config)
            print(f"✓ Loaded OCI config from {self.config_file} (profile: {self.profile})")
            return config
        except Exception as e:
            print(f"Error loading OCI configuration: {e}")
            sys.exit(1)

    def flatten_dict(self, data: Dict, parent_key: str = '', sep: str = '_') -> Dict:
        """
        Recursively flatten nested dictionary.

        Args:
            data: Dictionary to flatten
            parent_key: Parent key for nested items
            sep: Separator between keys

        Returns:
            Flattened dictionary
        """
        items = []

        for key, value in data.items():
            new_key = f"{parent_key}{sep}{key}" if parent_key else key

            if isinstance(value, dict):
                # Recursively flatten nested dictionaries
                items.extend(self.flatten_dict(value, new_key, sep=sep).items())
            elif isinstance(value, list):
                # Handle lists by converting to JSON string for complex objects
                # or creating indexed keys for simple values
                if value and isinstance(value[0], dict):
                    # For list of dicts, create indexed flattened dicts
                    for idx, item in enumerate(value):
                        if isinstance(item, dict):
                            items.extend(
                                self.flatten_dict(item, f"{new_key}_{idx}", sep=sep).items()
                            )
                        else:
                            items.append((f"{new_key}_{idx}", str(item)))
                else:
                    # For simple lists, convert to comma-separated string
                    items.append((new_key, ', '.join(map(str, value)) if value else ''))
            else:
                # Handle None, primitives, and other types
                items.append((new_key, str(value) if value is not None else ''))

        return dict(items)

    def parse_audit_event(self, event: Any) -> Dict:
        """
        Parse OCI audit event into flat dictionary.

        Args:
            event: OCI audit event object

        Returns:
            Flattened dictionary of event data
        """
        # Convert OCI object to dictionary
        if hasattr(event, '__dict__'):
            event_dict = {}
            for attr in dir(event):
                if not attr.startswith('_') and not callable(getattr(event, attr)):
                    value = getattr(event, attr)
                    if value is not None:
                        # Convert datetime objects to ISO format strings
                        if isinstance(value, datetime):
                            event_dict[attr] = value.isoformat()
                        else:
                            event_dict[attr] = value
        else:
            event_dict = event

        # Flatten nested structures
        return self.flatten_dict(event_dict)

    def fetch_audit_logs(self, start_time: datetime, end_time: datetime,
                        compartment_id: str) -> List[Dict]:
        """
        Fetch audit logs from OCI for specified time range.

        Args:
            start_time: Start datetime for log query
            end_time: End datetime for log query
            compartment_id: OCI compartment ID

        Returns:
            List of flattened audit events
        """
        print(f"\nFetching audit logs:")
        print(f"  Region: {self.config['region']}")
        print(f"  Compartment: {compartment_id}")
        print(f"  Start time: {start_time.isoformat()}")
        print(f"  End time: {end_time.isoformat()}")

        all_events = []
        page = None
        page_count = 0

        try:
            while True:
                page_count += 1
                print(f"  Fetching page {page_count}...", end='', flush=True)

                # Query audit logs
                response = self.audit_client.list_events(
                    compartment_id=compartment_id,
                    start_time=start_time,
                    end_time=end_time,
                    page=page
                )

                # Parse events
                for event in response.data:
                    parsed_event = self.parse_audit_event(event)
                    all_events.append(parsed_event)

                print(f" {len(response.data)} events")

                # Check if there are more pages
                if not response.has_next_page:
                    break

                page = response.next_page

        except Exception as e:
            print(f"\nError fetching audit logs: {e}")
            raise

        print(f"\n✓ Total events fetched: {len(all_events)}")
        return all_events

    def write_to_csv(self, events: List[Dict], output_file: str):
        """
        Write audit events to CSV file.

        Args:
            events: List of flattened audit event dictionaries
            output_file: Path to output CSV file
        """
        if not events:
            print("No events to write to CSV")
            return

        # Collect all unique keys from all events
        all_keys = set()
        for event in events:
            all_keys.update(event.keys())

        # Sort keys for consistent column ordering
        fieldnames = sorted(all_keys)

        print(f"\nWriting {len(events)} events to {output_file}")
        print(f"  Total columns: {len(fieldnames)}")

        try:
            with open(output_file, 'w', newline='', encoding='utf-8') as csvfile:
                writer = csv.DictWriter(csvfile, fieldnames=fieldnames,
                                       extrasaction='ignore')
                writer.writeheader()

                for event in events:
                    # Fill missing keys with empty strings
                    row = {key: event.get(key, '') for key in fieldnames}
                    writer.writerow(row)

            print(f"✓ CSV file created: {output_file}")

            # Print file size
            file_size = os.path.getsize(output_file)
            if file_size > 1024 * 1024:
                print(f"  File size: {file_size / (1024 * 1024):.2f} MB")
            else:
                print(f"  File size: {file_size / 1024:.2f} KB")

        except Exception as e:
            print(f"Error writing CSV file: {e}")
            raise

    def download_logs(self, start_date: str, end_date: str,
                     compartment_id: str, output_dir: str = "./output"):
        """
        Download audit logs and save to CSV.

        Args:
            start_date: Start date (YYYY-MM-DD format)
            end_date: End date (YYYY-MM-DD format)
            compartment_id: OCI compartment ID
            output_dir: Output directory for CSV files
        """
        # Parse dates
        try:
            start_time = datetime.strptime(start_date, "%Y-%m-%d")
            end_time = datetime.strptime(end_date, "%Y-%m-%d")

            # Set end time to end of day
            end_time = end_time.replace(hour=23, minute=59, second=59)

        except ValueError as e:
            print(f"Error parsing dates: {e}")
            print("Please use YYYY-MM-DD format")
            sys.exit(1)

        # Validate date range
        if start_time > end_time:
            print("Error: Start date must be before end date")
            sys.exit(1)

        # Create output directory
        os.makedirs(output_dir, exist_ok=True)

        # Fetch audit logs
        events = self.fetch_audit_logs(start_time, end_time, compartment_id)

        # Generate output filename with date and region
        region_name = self.config['region'].replace('-', '_')
        date_range = f"{start_date}_to_{end_date}".replace('-', '')
        output_file = os.path.join(
            output_dir,
            f"oci_audit_logs_{region_name}_{date_range}.csv"
        )

        # Write to CSV
        self.write_to_csv(events, output_file)


def main():
    """Main entry point for the script."""
    parser = argparse.ArgumentParser(
        description='Download OCI Audit logs and save to CSV files',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Download logs for a specific date range and region
  python oci_audit_downloader.py \\
    --start-date 2024-01-01 \\
    --end-date 2024-01-31 \\
    --compartment-id ocid1.compartment.oc1..xxxxxx \\
    --region us-ashburn-1

  # Use a specific config file and profile
  python oci_audit_downloader.py \\
    --config ~/.oci/config \\
    --profile PRODUCTION \\
    --start-date 2024-01-01 \\
    --end-date 2024-01-31 \\
    --compartment-id ocid1.compartment.oc1..xxxxxx

  # Specify custom output directory
  python oci_audit_downloader.py \\
    --start-date 2024-01-01 \\
    --end-date 2024-01-31 \\
    --compartment-id ocid1.compartment.oc1..xxxxxx \\
    --output-dir /path/to/output
        """
    )

    parser.add_argument(
        '--config',
        help='Path to OCI config file (default: ~/.oci/config)',
        default=None
    )

    parser.add_argument(
        '--profile',
        help='Profile name in OCI config file (default: DEFAULT)',
        default='DEFAULT'
    )

    parser.add_argument(
        '--region',
        help='OCI region (e.g., us-ashburn-1, us-phoenix-1)',
        required=True
    )

    parser.add_argument(
        '--start-date',
        help='Start date for logs (YYYY-MM-DD format)',
        required=True
    )

    parser.add_argument(
        '--end-date',
        help='End date for logs (YYYY-MM-DD format)',
        required=True
    )

    parser.add_argument(
        '--compartment-id',
        help='OCI Compartment ID (ocid1.compartment.oc1..xxxxxx)',
        required=True
    )

    parser.add_argument(
        '--output-dir',
        help='Output directory for CSV files (default: ./output)',
        default='./output'
    )

    args = parser.parse_args()

    # Create downloader instance
    downloader = OCIAuditDownloader(
        config_file=args.config,
        profile=args.profile,
        region=args.region
    )

    # Download logs
    downloader.download_logs(
        start_date=args.start_date,
        end_date=args.end_date,
        compartment_id=args.compartment_id,
        output_dir=args.output_dir
    )

    print("\n✓ Done!")


if __name__ == '__main__':
    main()
