#!/usr/bin/env python3
"""
Installation script for Market Analysis AI System
"""

import os
import sys
import subprocess
import shutil
from pathlib import Path


def check_python_version():
    """Check if Python version is compatible"""
    
    required_version = (3, 9)
    current_version = sys.version_info[:2]
    
    if current_version < required_version:
        print(f"❌ Python {required_version[0]}.{required_version[1]}+ is required")
        print(f"   Current version: {current_version[0]}.{current_version[1]}")
        return False
    
    print(f"✅ Python version: {current_version[0]}.{current_version[1]}")
    return True


def check_dependencies():
    """Check system dependencies"""
    
    print("Checking system dependencies...")
    
    # Check pip
    try:
        subprocess.run([sys.executable, "-m", "pip", "--version"], 
                      check=True, capture_output=True)
        print("✅ pip is available")
    except subprocess.CalledProcessError:
        print("❌ pip is not available")
        return False
    
    # Check git (optional)
    if shutil.which("git"):
        print("✅ git is available")
    else:
        print("⚠️  git not found (optional)")
    
    # Check MongoDB (optional check)
    if shutil.which("mongod"):
        print("✅ MongoDB found")
    else:
        print("⚠️  MongoDB not found in PATH (may be installed elsewhere)")
    
    return True


def install_requirements():
    """Install Python requirements"""
    
    print("Installing Python requirements...")
    
    requirements_file = Path("requirements.txt")
    
    if not requirements_file.exists():
        print("❌ requirements.txt not found")
        return False
    
    try:
        subprocess.run([
            sys.executable, "-m", "pip", "install", "-r", str(requirements_file)
        ], check=True)
        print("✅ Requirements installed successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed to install requirements: {e}")
        return False


def create_directories():
    """Create necessary directories"""
    
    print("Creating directories...")
    
    directories = [
        "logs",
        "cache",
        "data",
        "scripts"
    ]
    
    for directory in directories:
        path = Path(directory)
        path.mkdir(exist_ok=True)
        print(f"✅ Created directory: {directory}")
    
    return True


def setup_configuration():
    """Setup configuration files"""
    
    print("Setting up configuration...")
    
    env_example = Path("env.example")
    env_file = Path(".env")
    
    if env_example.exists() and not env_file.exists():
        shutil.copy(env_example, env_file)
        print("✅ Created .env from template")
        print("⚠️  Please edit .env with your actual configuration values")
    elif env_file.exists():
        print("✅ .env file already exists")
    else:
        print("❌ env.example not found")
        return False
    
    return True


def test_installation():
    """Test the installation"""
    
    print("Testing installation...")
    
    try:
        # Test import of main modules
        sys.path.insert(0, "src")
        
        from src.config import config
        print("✅ Configuration module loaded")
        
        from src.database import initialize_database
        print("✅ Database module loaded")
        
        from src.core import MarketAnalysisScheduler
        print("✅ Core modules loaded")
        
        print("✅ Installation test passed")
        return True
        
    except ImportError as e:
        print(f"❌ Import error: {e}")
        return False
    except Exception as e:
        print(f"❌ Test failed: {e}")
        return False


def print_next_steps():
    """Print next steps for user"""
    
    print("\n" + "="*60)
    print("INSTALLATION COMPLETE!")
    print("="*60)
    print("\nNext steps:")
    print("1. Edit .env file with your API keys and configuration:")
    print("   - PERPLEXITY_API_KEY")
    print("   - ANTHROPIC_API_KEY")
    print("   - SMTP email settings")
    print("   - MongoDB connection (if not local)")
    print()
    print("2. Setup MongoDB database:")
    print("   python scripts/setup_mongodb.py")
    print()
    print("3. Test configuration:")
    print("   python main.py test")
    print()
    print("4. Run your first analysis:")
    print("   python main.py run")
    print()
    print("5. Start as daemon (scheduled execution):")
    print("   python main.py daemon")
    print()
    print("For help: python main.py --help")
    print("Documentation: README.md")


def main():
    """Main installation function"""
    
    print("=== Market Analysis AI System Installation ===")
    print()
    
    steps = [
        ("Checking Python version", check_python_version),
        ("Checking system dependencies", check_dependencies),
        ("Installing Python requirements", install_requirements),
        ("Creating directories", create_directories),
        ("Setting up configuration", setup_configuration),
        ("Testing installation", test_installation)
    ]
    
    for step_name, step_func in steps:
        print(f"\n{step_name}...")
        
        if not step_func():
            print(f"\n❌ Installation failed at: {step_name}")
            return False
    
    print_next_steps()
    return True


if __name__ == "__main__":
    try:
        success = main()
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\nInstallation interrupted by user")
        sys.exit(0)
    except Exception as e:
        print(f"\nInstallation error: {e}")
        sys.exit(1)