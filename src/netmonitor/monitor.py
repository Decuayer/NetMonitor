"""
Network Monitor - Main Application
Orchestrates packet capture, processing, and dashboard
Requires root on macOS and Linux
"""

import sys
import os
import time
import threading
import signal
from datetime import datetime

# Import all components
from .packet_sniffer import PacketSniffer
from .process_mapper import get_mapper
from .dns_resolver import get_resolver
from .database import NetworkDatabase
from .data_aggregator import get_aggregator
from . import config
from . import platform_support


class NetworkMonitor:
    """
    Main Network Monitor application.
    Coordinates packet capture, processing, and data storage.
    """
    
    def __init__(self, interface=None):
        """
        Initialize the network monitor.
        
        Args:
            interface: Interface to capture on (None = auto-detect)
        """
        self.interface = interface
        self.sniffer = None
        self.processor_thread = None
        self.is_running = False
        
        # Initialize components
        self.db = NetworkDatabase()
        self.mapper = get_mapper()
        self.resolver = get_resolver()
        self.aggregator = get_aggregator()
        
        # Addresses of this host, used to tell incoming from outgoing packets
        self.local_ips = platform_support.local_addresses()
        
        # Batch processing
        self.batch_buffer = []
        self.batch_lock = threading.Lock()
        
        print("Network Monitor initialized")
    
    def packet_processor_worker(self):
        """
        Worker thread that processes captured packets.
        Enriches packets with process info, DNS resolution, and stores in DB.
        """
        print("Packet processor thread started")
        
        while self.is_running:
            try:
                # Get packet from sniffer queue (with timeout)
                packet_data = self.sniffer.get_packet(timeout=1.0)
                
                if packet_data is None:
                    continue
                
                # Enrich packet data
                enriched_data = self._enrich_packet(packet_data)
                
                # Add to aggregator for real-time stats
                self.aggregator.add_packet(enriched_data)
                
                # Add to batch buffer for database
                with self.batch_lock:
                    self.batch_buffer.append(enriched_data)
                    
                    # Insert batch when buffer is full
                    if len(self.batch_buffer) >= config.BATCH_INSERT_SIZE:
                        self.db.insert_batch(self.batch_buffer)
                        self.batch_buffer.clear()
            
            except Exception as e:
                # Log error but don't crash the processor
                print(f"Error processing packet: {e}")
        
        # Flush remaining packets on shutdown
        with self.batch_lock:
            if self.batch_buffer:
                self.db.insert_batch(self.batch_buffer)
                self.batch_buffer.clear()
        
        print("Packet processor thread stopped")
    
    def _enrich_packet(self, packet_data: dict) -> dict:
        """
        Enrich packet data with process info, DNS, and categorization.
        
        Args:
            packet_data: Raw packet data from sniffer
            
        Returns:
            Enriched packet data dictionary
        """
        enriched = packet_data.copy()
        
        # Find process using this connection (local end may be src or dst)
        local_port, remote_ip, remote_port = platform_support.local_side(
            packet_data, self.local_ips
        )
        
        if local_port:
            pid, process_name = self.mapper.find_process_by_port(
                local_port, remote_ip, remote_port
            )
            
            if process_name:
                # Get user-friendly app name
                app_name = self.mapper.get_app_name_from_process_name(process_name)
                enriched['app_name'] = app_name
                enriched['pid'] = pid
            else:
                enriched['app_name'] = 'Unknown'
                enriched['pid'] = None
        else:
            enriched['app_name'] = 'Unknown'
            enriched['pid'] = None
        
        # Resolve the remote IP to a hostname (stored as dest_hostname)
        if remote_ip and not self.resolver.is_local_ip(remote_ip):
            hostname, category = self.resolver.resolve_and_categorize(remote_ip)
            enriched['dest_hostname'] = hostname
            enriched['category'] = category
        else:
            enriched['dest_hostname'] = 'Local Network'
            enriched['category'] = 'Local'
        
        return enriched
    
    def start(self):
        """Start the network monitor"""
        if self.is_running:
            print("Monitor is already running")
            return
        
        print("\n" + "="*60)
        print("Starting Network Monitor")
        print("="*60)
        
        # Check for capture permissions (root, or CAP_NET_RAW on Linux)
        if not platform_support.has_capture_privileges():
            print("\n❌ ERROR: This application requires root privileges")
            print("Please run with: sudo netmonitor run")
            print("\n" + platform_support.privilege_hint())
            sys.exit(1)
        if not platform_support.is_root():
            print("ℹ️  Running without root: processes of other users may "
                  "show up as 'Unknown'.")
        
        self.is_running = True
        
        # Start packet sniffer
        self.sniffer = PacketSniffer(interface=self.interface)
        print(f"\n🔍 Starting packet sniffer on interface: {self.sniffer.interface or 'scapy default'}")
        self.sniffer.start()
        
        # Wait a moment for sniffer to initialize
        time.sleep(2)
        
        # Start packet processor thread
        print("⚙️  Starting packet processor thread...")
        self.processor_thread = threading.Thread(
            target=self.packet_processor_worker,
            daemon=True,
            name="PacketProcessorThread"
        )
        self.processor_thread.start()
        
        print("\n✅ Network Monitor is now running!")
        print(f"📊 Dashboard: Start with 'netmonitor dashboard'")
        print(f"💾 Database: {self.db.db_path}")
        print(f"⏹️  Stop: Press Ctrl+C\n")
        print("="*60 + "\n")
    
    def stop(self):
        """Stop the network monitor"""
        if not self.is_running:
            return
        
        print("\n\n" + "="*60)
        print("Stopping Network Monitor...")
        print("="*60)
        
        self.is_running = False
        
        # Stop packet sniffer
        if self.sniffer:
            self.sniffer.stop()
        
        # Wait for processor thread to finish
        if self.processor_thread:
            print("Waiting for packet processor to finish...")
            self.processor_thread.join(timeout=5)
        
        # Print summary
        print("\n📊 Session Summary:")
        print(self.aggregator.get_summary())
        
        print("\n✅ Network Monitor stopped")
        print("="*60 + "\n")
    
    def run(self):
        """Run the monitor until interrupted"""
        self.start()
        
        try:
            # Keep main thread alive
            while self.is_running:
                time.sleep(1)
                
                # Print periodic status (every 30 seconds)
                if int(self.sniffer.get_uptime()) % 30 == 0:
                    stats = self.aggregator.get_current_stats()
                    print(f"[Status] Packets: {stats['total_packets']:,} | "
                          f"Apps: {stats['active_apps']} | "
                          f"Rate: {stats['current_rate']/1024:.2f} KB/s")
        
        except KeyboardInterrupt:
            print("\n\n⚠️  Interrupt received (Ctrl+C)")
        finally:
            self.stop()


def print_banner():
    """Print application banner"""
    banner = """
    ╔═══════════════════════════════════════════════════════════╗
    ║                                                           ║
    ║        🌐 Network Monitor for macOS & Linux 🌐           ║
    ║                                                           ║
    ║     Real-time Network Traffic Analysis & Monitoring       ║
    ║                                                           ║
    ╚═══════════════════════════════════════════════════════════╝
    """
    print(banner)


def check_dependencies():
    """Check if all required dependencies are installed"""
    missing = []
    
    try:
        import scapy
    except ImportError:
        missing.append('scapy')
    
    try:
        import psutil
    except ImportError:
        missing.append('psutil')
    
    if missing:
        print("❌ Missing required dependencies:")
        for pkg in missing:
            print(f"   - {pkg}")
        print("\nInstall with: pip install netmonitor  (or apt install python3-scapy python3-psutil)")
        sys.exit(1)


def main(interface=None):
    """Run the monitor in the foreground until interrupted."""
    print_banner()
    
    # Check dependencies
    check_dependencies()
    
    # Create and run monitor
    monitor = NetworkMonitor(interface=interface)
    
    # Set up signal handler for clean shutdown
    def signal_handler(sig, frame):
        print("\n⚠️  Signal received, shutting down...")
        monitor.stop()
        sys.exit(0)
    
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    # Run monitor
    monitor.run()


if __name__ == "__main__":
    main()