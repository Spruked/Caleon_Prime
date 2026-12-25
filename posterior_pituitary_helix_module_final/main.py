#!/usr/bin/env python3
"""
Posterior Pituitary Helix Module - CLI Entry Point

Command-line interface for the posterior pituitary helix system.
Provides interactive commands for system control and monitoring.
"""

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Dict, Any, Optional

# Import our core modules
from posterior_pituitary_helix import PosteriorPituitaryHelix, HormoneType
from core_principles import CorePrinciples


class HelixCLI:
    """Command-line interface for the posterior pituitary helix system"""
    
    def __init__(self):
        """Initialize the CLI with system instances"""
        self.helix_system = PosteriorPituitaryHelix()
        self.core_principles = CorePrinciples()
        self.running = False
    
    def run_interactive_mode(self):
        """Run interactive command-line mode"""
        print("=" * 60)
        print("Posterior Pituitary Helix System - Interactive Mode")
        print("=" * 60)
        print("Type 'help' for available commands or 'quit' to exit")
        print()
        
        self.running = True
        
        while self.running:
            try:
                command = input("helix> ").strip().lower()
                
                if not command:
                    continue
                
                self.process_command(command)
                
            except KeyboardInterrupt:
                print("\nExiting...")
                break
            except EOFError:
                print("\nExiting...")
                break
            except Exception as e:
                print(f"Error: {e}")
    
    def process_command(self, command: str):
        """Process a single command"""
        parts = command.split()
        cmd = parts[0] if parts else ""
        
        if cmd == "help":
            self.show_help()
        elif cmd == "status":
            self.show_status()
        elif cmd == "stimulate":
            self.handle_stimulate_command(parts[1:])
        elif cmd == "simulate":
            self.handle_simulate_command(parts[1:])
        elif cmd == "release":
            self.handle_release_command(parts[1:])
        elif cmd == "reset":
            self.reset_system()
        elif cmd == "history":
            self.show_history(parts[1:])
        elif cmd == "principles":
            self.show_principles()
        elif cmd == "monitor":
            self.monitor_mode(parts[1:])
        elif cmd == "save":
            self.save_state(parts[1:])
        elif cmd == "load":
            self.load_state(parts[1:])
        elif cmd in ["quit", "exit"]:
            self.running = False
            print("Goodbye!")
        else:
            print(f"Unknown command: {cmd}")
            print("Type 'help' for available commands")
    
    def show_help(self):
        """Display help information"""
        help_text = """
Available Commands:
==================

System Control:
  status                    - Show current system status
  reset                     - Reset system to initial state
  stimulate <strength> <type> - Apply stimulus (strength: 0-1, type: osmotic/neural/hormonal)
  release <duration>        - Simulate hormone release (duration in time units)
  
Simulation:
  simulate <steps>          - Run multi-step simulation
  monitor <seconds>         - Monitor system in real-time for specified seconds
  
Data Management:
  history [limit]           - Show system history (optional limit)
  save <filename>           - Save current state to file
  load <filename>           - Load state from file
  
Information:
  principles                - Show core system principles
  help                      - Show this help message
  
Control:
  quit/exit                 - Exit the program

Examples:
  stimulate 0.5 osmotic     - Apply 50% osmotic stimulus
  simulate 100              - Run 100-step simulation
  monitor 30                - Monitor for 30 seconds
  history 50                - Show last 50 states
"""
        print(help_text)
    
    def show_status(self):
        """Display current system status"""
        status = self.helix_system.get_system_status()
        
        print("\nCurrent System Status:")
        print("=" * 40)
        print(f"Activation Level:     {status['activation_level']:.4f}")
        print(f"Spiral Tension:       {status['spiral_tension']:.4f}")
        print(f"Release Rate:         {status['release_rate']:.4f}")
        print(f"Time Step:            {status['time_step']}")
        print(f"History Length:       {status['history_length']}")
        print()
        print("Hormone Concentrations:")
        for hormone, concentration in status['hormone_concentrations'].items():
            print(f"  {hormone.capitalize():12}: {concentration:.2f} ng/mL")
        print()
    
    def handle_stimulate_command(self, args):
        """Handle stimulate command"""
        if len(args) < 2:
            print("Usage: stimulate <strength> <type>")
            print("  strength: 0.0 - 1.0")
            print("  type: osmotic, neural, hormonal")
            return
        
        try:
            strength = float(args[0])
            stimulus_type = args[1]
            
            if not 0.0 <= strength <= 1.0:
                print("Strength must be between 0.0 and 1.0")
                return
            
            if stimulus_type not in ["osmotic", "neural", "hormonal"]:
                print("Type must be: osmotic, neural, or hormonal")
                return
            
            self.helix_system.stimulate(strength, stimulus_type)
            self.helix_system.update_state()
            
            print(f"Applied {stimulus_type} stimulus with strength {strength}")
            self.show_status()
            
        except ValueError:
            print("Invalid strength value. Must be a number between 0.0 and 1.0")
    
    def handle_simulate_command(self, args):
        """Handle simulate command"""
        steps = 100  # default
        
        if args:
            try:
                steps = int(args[0])
                if steps <= 0 or steps > 1000:
                    print("Steps must be between 1 and 1000")
                    return
            except ValueError:
                print("Invalid steps value. Must be an integer")
                return
        
        print(f"Running {steps}-step simulation...")
        dynamics = self.helix_system.get_helix_dynamics(steps)
        
        print(f"\nSimulation Complete ({steps} steps)")
        print("=" * 40)
        print(f"Final Activation:     {dynamics[-1].activation_level:.4f}")
        print(f"Peak Activation:      {max(d.activation_level for d in dynamics):.4f}")
        print(f"Average Release Rate: {sum(d.release_rate for d in dynamics) / len(dynamics):.4f}")
        print()
    
    def handle_release_command(self, args):
        """Handle hormone release command"""
        duration = 1.0  # default
        
        if args:
            try:
                duration = float(args[0])
                if duration <= 0 or duration > 10:
                    print("Duration must be between 0.1 and 10.0")
                    return
            except ValueError:
                print("Invalid duration value. Must be a number")
                return
        
        released = self.helix_system.release_hormones(duration)
        
        print(f"\nHormone Release Simulation (Duration: {duration})")
        print("=" * 50)
        print("Released Amounts:")
        for hormone, amount in released.items():
            print(f"  {hormone.value.capitalize():12}: {amount:.4f} ng/mL")
        
        print("\nRemaining Concentrations:")
        status = self.helix_system.get_system_status()
        for hormone, concentration in status['hormone_concentrations'].items():
            print(f"  {hormone.capitalize():12}: {concentration:.2f} ng/mL")
        print()
    
    def reset_system(self):
        """Reset the system to initial conditions"""
        self.helix_system.reset()
        print("System reset to initial conditions")
        self.show_status()
    
    def show_history(self, args):
        """Show system history"""
        limit = 10  # default
        
        if args:
            try:
                limit = int(args[0])
                if limit <= 0 or limit > 1000:
                    print("Limit must be between 1 and 1000")
                    return
            except ValueError:
                print("Invalid limit value. Must be an integer")
                return
        
        history = self.helix_system.state_history[-limit:] if self.helix_system.state_history else []
        
        if not history:
            print("No history available")
            return
        
        print(f"\nSystem History (Last {len(history)} states):")
        print("=" * 80)
        print(f"{'Step':>6} {'Activation':>12} {'Tension':>10} {'Rate':>10} {'Vasopressin':>12} {'Oxytocin':>10}")
        print("-" * 80)
        
        for state in history:
            vasopressin = state.hormone_concentrations[HormoneType.VASOPRESSIN]
            oxytocin = state.hormone_concentrations[HormoneType.OXYTOCIN]
            
            print(f"{state.timestamp:6.0f} {state.activation_level:12.4f} {state.spiral_tension:10.4f} "
                  f"{state.release_rate:10.4f} {vasopressin:12.2f} {oxytocin:10.2f}")
        print()
    
    def show_principles(self):
        """Show core system principles"""
        print("\nCore System Principles:")
        print("=" * 50)
        
        for name, principle in self.core_principles.principles.items():
            print(f"\n{name.replace('_', ' ').title()}:")
            print(f"  Type: {principle['type'].value}")
            print(f"  Description: {principle['description']}")
            print(f"  Priority: {principle['priority']}")
        
        print("\nSystem Thresholds:")
        print("-" * 30)
        for name, value in self.core_principles.thresholds.items():
            print(f"  {name.replace('_', ' ').title():20}: {value:.3f}")
        print()
    
    def monitor_mode(self, args):
        """Real-time monitoring mode"""
        duration = 30  # default seconds
        
        if args:
            try:
                duration = int(args[0])
                if duration <= 0 or duration > 300:
                    print("Duration must be between 1 and 300 seconds")
                    return
            except ValueError:
                print("Invalid duration value. Must be an integer")
                return
        
        print(f"Monitoring system for {duration} seconds (Ctrl+C to stop)...")
        print("=" * 60)
        
        start_time = time.time()
        
        try:
            while time.time() - start_time < duration:
                # Update system
                self.helix_system.update_state()
                
                # Display current status
                status = self.helix_system.get_system_status()
                elapsed = time.time() - start_time
                
                print(f"\r[{elapsed:6.1f}s] Activation: {status['activation_level']:.4f} | "
                      f"Tension: {status['spiral_tension']:.4f} | "
                      f"Rate: {status['release_rate']:.4f}", end="")
                
                time.sleep(0.5)
            
            print(f"\nMonitoring complete ({duration}s)")
            
        except KeyboardInterrupt:
            print(f"\nMonitoring stopped by user")
    
    def save_state(self, args):
        """Save current state to file"""
        if not args:
            filename = "helix_state.json"
        else:
            filename = args[0]
        
        try:
            status = self.helix_system.get_system_status()
            
            # Convert enum keys to strings for JSON serialization
            status['hormone_concentrations'] = {
                hormone: concentration 
                for hormone, concentration in status['hormone_concentrations'].items()
            }
            
            with open(filename, 'w') as f:
                json.dump(status, f, indent=2)
            
            print(f"State saved to {filename}")
            
        except Exception as e:
            print(f"Error saving state: {e}")
    
    def load_state(self, args):
        """Load state from file"""
        if not args:
            print("Usage: load <filename>")
            return
        
        filename = args[0]
        
        try:
            with open(filename, 'r') as f:
                state = json.load(f)
            
            # TODO: Implement state restoration
            print(f"State loaded from {filename} (restoration not yet implemented)")
            print("Loaded state:")
            for key, value in state.items():
                print(f"  {key}: {value}")
            
        except FileNotFoundError:
            print(f"File not found: {filename}")
        except json.JSONDecodeError:
            print(f"Invalid JSON in file: {filename}")
        except Exception as e:
            print(f"Error loading state: {e}")


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(
        description="Posterior Pituitary Helix System CLI",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    
    parser.add_argument(
        "--interactive", "-i",
        action="store_true",
        help="Run in interactive mode"
    )
    
    parser.add_argument(
        "--status", "-s",
        action="store_true",
        help="Show system status and exit"
    )
    
    parser.add_argument(
        "--simulate",
        type=int,
        metavar="STEPS",
        help="Run simulation for specified steps"
    )
    
    parser.add_argument(
        "--stimulate",
        nargs=2,
        metavar=("STRENGTH", "TYPE"),
        help="Apply stimulus (strength 0-1, type: osmotic/neural/hormonal)"
    )
    
    parser.add_argument(
        "--config",
        metavar="FILE",
        help="Load configuration from JSON file"
    )
    
    args = parser.parse_args()
    
    cli = HelixCLI()
    
    # Load configuration if specified
    if args.config:
        try:
            with open(args.config, 'r') as f:
                config = json.load(f)
            print(f"Loaded configuration from {args.config}")
            # TODO: Apply configuration to system
        except Exception as e:
            print(f"Error loading configuration: {e}")
            return 1
    
    # Handle command-line arguments
    if args.status:
        cli.show_status()
    elif args.simulate:
        print(f"Running {args.simulate}-step simulation...")
        dynamics = cli.helix_system.get_helix_dynamics(args.simulate)
        print(f"Simulation complete. Final activation: {dynamics[-1].activation_level:.4f}")
    elif args.stimulate:
        try:
            strength = float(args.stimulate[0])
            stimulus_type = args.stimulate[1]
            cli.helix_system.stimulate(strength, stimulus_type)
            cli.helix_system.update_state()
            print(f"Applied {stimulus_type} stimulus with strength {strength}")
            cli.show_status()
        except Exception as e:
            print(f"Error applying stimulus: {e}")
            return 1
    elif args.interactive or len(sys.argv) == 1:
        # Default to interactive mode if no other arguments
        cli.run_interactive_mode()
    else:
        parser.print_help()
    
    return 0


if __name__ == "__main__":
    sys.exit(main())