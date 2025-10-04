#!/usr/bin/env python3
"""
Enhanced Inscription Analyzer v2
Integrates Nintondo scraper with inscription analyzer
Prompts user for all inputs interactively
"""

import json
import os
import hashlib
import requests
import time
from pathlib import Path
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import TimeoutException, NoSuchElementException

class EnhancedInscriptionAnalyzer:
    def __init__(self):
        """Initialize the enhanced analyzer"""
        self.source_folder = ""
        self.json_file = ""
        self.output_json = ""
        self.api_endpoint = "https://pepe-mainnet-content.nintondo.io/content/"
        self.verified_inscriptions = []
        self.pending_updates = {}
        self.local_hashes = {}
        self.inscription_hashes = {}
        self.json_data = []
        self.driver = None
        
    def get_user_inputs(self):
        """Get all required inputs from user"""
        print("🚀 Enhanced Inscription Analyzer v2")
        print("=" * 60)
        print("This tool will:")
        print("1. Use existing inscription IDs (or scrape new ones)")
        print("2. Hash your local images")
        print("3. Match and assign correct inscription IDs")
        print("=" * 60)
        
        # Check if inscriptions.json exists
        inscriptions_file = "/Users/NodeRunners/Desktop/Completed Projects/Pepinals/Tools/Hash Analyzer/inscriptions.json"
        use_existing = False
        
        if os.path.exists(inscriptions_file):
            print(f"\n📄 FOUND EXISTING INSCRIPTIONS FILE")
            print(f"Found: {inscriptions_file}")
            
            try:
                with open(inscriptions_file, 'r') as f:
                    existing_inscriptions = json.load(f)
                print(f"📊 Contains {len(existing_inscriptions)} inscription IDs")
                
                use_existing = input("\n🔄 Use existing inscriptions? (y/n): ").strip().lower()
                use_existing = use_existing in ['y', 'yes']
                
            except Exception as e:
                print(f"❌ Error reading existing file: {e}")
                use_existing = False
        
        if use_existing:
            # Load existing inscriptions
            self.verified_inscriptions = existing_inscriptions
            print(f"✅ Using {len(self.verified_inscriptions)} existing inscription IDs")
        else:
            # Get wallet address for scraping
            wallet_address = self.get_wallet_address()
        
        # Get source folder for images
        self.source_folder = self.get_source_folder()
        
        # Get collection JSON file
        self.json_file = self.get_collection_json()
        
        # Set output file path
        self.output_json = self.get_output_path()
        
        print(f"\n📋 Configuration Summary:")
        if use_existing:
            print(f"  📄 Using existing inscriptions: {len(self.verified_inscriptions)} IDs")
        else:
            print(f"  🔗 Wallet: {wallet_address}")
        print(f"  📁 Source folder: {self.source_folder}")
        print(f"  📄 Collection JSON: {self.json_file}")
        print(f"  💾 Output JSON: {self.output_json}")
        
        confirm = input(f"\n✅ Proceed with these settings? (y/n): ").strip().lower()
        if confirm not in ['y', 'yes']:
            print("❌ Operation cancelled")
            return False
            
        return wallet_address if not use_existing else None
    
    def get_wallet_address(self):
        """Get wallet address from user"""
        print("\n🔗 WALLET ADDRESS")
        print("Enter the wallet address to scrape for inscription IDs")
        print("Example: PXwoJ2qqYUVLFN2gPj7ThhQL1PorpfTUeQ")
        
        while True:
            wallet_address = input("\n🔗 Wallet Address: ").strip()
            
            if not wallet_address:
                print("❌ Please enter a valid wallet address")
                continue
            
            if len(wallet_address) < 10:
                print("❌ Wallet address seems too short. Please check and try again.")
                continue
            
            print(f"\n📍 You entered: {wallet_address}")
            confirm = input("✅ Is this correct? (y/n): ").strip().lower()
            
            if confirm in ['y', 'yes']:
                return wallet_address
            elif confirm in ['n', 'no']:
                print("🔄 Let's try again...")
                continue
            else:
                print("❌ Please enter 'y' for yes or 'n' for no")
                continue
    
    def get_source_folder(self):
        """Get source folder path from user"""
        print("\n📁 SOURCE FOLDER")
        print("Enter the path to the folder containing your images")
        print("Example: /Users/NodeRunners/Desktop/Completed Projects/Pepinals/Pixel Pepes/pepe_images/completed")
        
        while True:
            folder_path = input("\n📁 Source folder path: ").strip()
            
            if not folder_path:
                print("❌ Please enter a folder path")
                continue
            
            # Expand user path and check if exists
            expanded_path = os.path.expanduser(folder_path)
            if not os.path.exists(expanded_path):
                print(f"❌ Folder does not exist: {expanded_path}")
                continue
            
            # Check if folder has images
            image_files = []
            for ext in ['.png', '.jpg', '.jpeg', '.webp', '.gif']:
                image_files.extend(Path(expanded_path).glob(f"*{ext}"))
            
            if not image_files:
                print(f"❌ No image files found in: {expanded_path}")
                continue
            
            print(f"\n📍 You entered: {expanded_path}")
            print(f"📊 Found {len(image_files)} image files")
            confirm = input("✅ Is this correct? (y/n): ").strip().lower()
            
            if confirm in ['y', 'yes']:
                return expanded_path
            elif confirm in ['n', 'no']:
                print("🔄 Let's try again...")
                continue
            else:
                print("❌ Please enter 'y' for yes or 'n' for no")
                continue
    
    def get_collection_json(self):
        """Get collection JSON file path from user"""
        print("\n📄 COLLECTION JSON")
        print("Enter the path to your collection JSON file")
        print("Example: /Users/NodeRunners/Desktop/Completed Projects/Pepinals/Pixel Pepes/pixelpepe.json")
        
        while True:
            json_path = input("\n📄 Collection JSON path: ").strip()
            
            if not json_path:
                print("❌ Please enter a JSON file path")
                continue
            
            # Expand user path and check if exists
            expanded_path = os.path.expanduser(json_path)
            if not os.path.exists(expanded_path):
                print(f"❌ File does not exist: {expanded_path}")
                continue
            
            # Try to load and validate JSON
            try:
                with open(expanded_path, 'r') as f:
                    data = json.load(f)
                
                if not isinstance(data, list):
                    print("❌ JSON file should contain an array of entries")
                    continue
                
                print(f"\n📍 You entered: {expanded_path}")
                print(f"📊 Found {len(data)} entries in JSON")
                confirm = input("✅ Is this correct? (y/n): ").strip().lower()
                
                if confirm in ['y', 'yes']:
                    return expanded_path
                elif confirm in ['n', 'no']:
                    print("🔄 Let's try again...")
                    continue
                else:
                    print("❌ Please enter 'y' for yes or 'n' for no")
                    continue
                    
            except json.JSONDecodeError:
                print("❌ Invalid JSON file")
                continue
            except Exception as e:
                print(f"❌ Error reading file: {e}")
                continue
    
    def get_output_path(self):
        """Get output JSON file path from user"""
        print("\n💾 OUTPUT JSON")
        print("Enter the filename for the output JSON file (will be created/overwritten)")
        print("Examples:")
        print("  - pixelpepeNintondo.json")
        print("  - myCollection.json")
        print("  - matched_inscriptions.json")
        print("\nThe file will be saved in: /Users/NodeRunners/Desktop/Completed Projects/Pepinals/")
        
        while True:
            filename = input("\n💾 Output JSON filename: ").strip()
            
            if not filename:
                print("❌ Please enter a filename")
                continue
            
            # Add .json extension if not provided
            if not filename.endswith('.json'):
                filename += '.json'
            
            # Create full path
            output_path = f"/Users/NodeRunners/Desktop/Completed Projects/Pepinals/{filename}"
            
            # Check if file exists and warn user
            if os.path.exists(output_path):
                print(f"\n⚠️  File already exists: {output_path}")
                overwrite = input("🔄 Overwrite existing file? (y/n): ").strip().lower()
                if overwrite not in ['y', 'yes']:
                    print("🔄 Let's try a different filename...")
                    continue
            
            print(f"\n📍 Full path: {output_path}")
            confirm = input("✅ Is this correct? (y/n): ").strip().lower()
            
            if confirm in ['y', 'yes']:
                return output_path
            elif confirm in ['n', 'no']:
                print("🔄 Let's try again...")
                continue
            else:
                print("❌ Please enter 'y' for yes or 'n' for no")
                continue
    
    def setup_selenium_driver(self):
        """Setup Chrome driver for scraping"""
        chrome_options = Options()
        chrome_options.add_argument("--headless")
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        chrome_options.add_argument("--disable-gpu")
        chrome_options.add_argument("--window-size=1920,1080")
        chrome_options.add_argument("--user-agent=Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36")
        
        try:
            self.driver = webdriver.Chrome(options=chrome_options)
            return True
        except Exception as e:
            print(f"❌ Error setting up Chrome driver: {e}")
            print("💡 Make sure you have Chrome and chromedriver installed")
            return False
    
    def scrape_inscriptions(self, wallet_address):
        """Scrape inscription IDs from Nintondo"""
        print(f"\n🌐 SCRAPING INSCRIPTIONS")
        print("=" * 60)
        print(f"Scraping wallet: {wallet_address}")
        
        url = f"https://nintondo.io/pepe/mainnet/profile/{wallet_address}?content_filter=images"
        
        try:
            self.driver.get(url)
            print("📄 Page loaded, waiting for content...")
            
            WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located((By.TAG_NAME, "body"))
            )
            
            inscriptions = set()
            previous_height = 0
            scroll_attempts = 0
            max_scroll_attempts = 50
            
            print("🔄 Scrolling and collecting inscription IDs...")
            
            while scroll_attempts < max_scroll_attempts:
                try:
                    links = self.driver.find_elements(By.CSS_SELECTOR, "a[href*='/pepe/mainnet/inscriptions/']")
                    new_inscriptions = []
                    
                    for link in links:
                        href = link.get_attribute("href")
                        if href and "/pepe/mainnet/inscriptions/" in href:
                            inscription_id = href.split("/")[-1]
                            if inscription_id:
                                new_inscriptions.append(inscription_id)
                    
                    before_count = len(inscriptions)
                    inscriptions.update(new_inscriptions)
                    new_count = len(inscriptions) - before_count
                    
                    if new_count > 0:
                        print(f"  📝 Found {new_count} new inscriptions (total: {len(inscriptions)})")
                    
                    current_height = self.driver.execute_script("return document.body.scrollHeight")
                    
                    if current_height == previous_height:
                        print("  📍 Reached bottom of page")
                        break
                    
                    previous_height = current_height
                    self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight)")
                    time.sleep(1.5)
                    scroll_attempts += 1
                    
                except Exception as e:
                    print(f"  ⚠️  Error during scraping: {e}")
                    break
            
            print(f"✅ Scraping complete! Found {len(inscriptions)} unique inscription IDs")
            return list(inscriptions)
            
        except Exception as e:
            print(f"❌ Error during scraping: {e}")
            return []
    
    def load_json_data(self):
        """Load collection JSON data"""
        print(f"\n📄 LOADING COLLECTION JSON")
        print("=" * 60)
        
        try:
            with open(self.json_file, 'r') as f:
                self.json_data = json.load(f)
            
            print(f"✅ Loaded {len(self.json_data)} entries from collection JSON")
            return True
            
        except Exception as e:
            print(f"❌ Error loading JSON: {e}")
            return False
    
    def hash_local_images(self):
        """Hash all local images"""
        print(f"\n📁 HASHING LOCAL IMAGES")
        print("=" * 60)
        print(f"Source folder: {self.source_folder}")
        
        source_path = Path(self.source_folder)
        if not source_path.exists():
            print(f"❌ Error: Source folder {self.source_folder} does not exist")
            return False
        
        image_extensions = ['.png', '.jpg', '.jpeg', '.webp', '.gif']
        image_files = []
        
        for ext in image_extensions:
            image_files.extend(source_path.glob(f"*{ext}"))
        
        print(f"📊 Found {len(image_files)} image files")
        print("=" * 60)
        
        for i, image_file in enumerate(image_files):
            try:
                number = int(image_file.stem)
                hash_value = self.hash_file(image_file)
                self.local_hashes[number] = hash_value
                print(f"[{i+1}/{len(image_files)}] ✅ {image_file.name} -> {hash_value}")
            except ValueError:
                print(f"[{i+1}/{len(image_files)}] ⚠️  Skipping {image_file.name} - not numeric")
            except Exception as e:
                print(f"[{i+1}/{len(image_files)}] ❌ Error hashing {image_file.name}: {e}")
            
            progress = ((i + 1) / len(image_files)) * 100
            print(f"  📊 Progress: {progress:.1f}%")
        
        print(f"\n✅ COMPLETED: Hashed {len(self.local_hashes)} local images")
        return True
    
    def hash_file(self, file_path):
        """Hash a file using MD5"""
        hash_md5 = hashlib.md5()
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                hash_md5.update(chunk)
        return hash_md5.hexdigest()
    
    def hash_inscription_content(self, inscription_id):
        """Hash inscription content from Nintondo API"""
        try:
            url = f"{self.api_endpoint}{inscription_id}"
            response = requests.get(url, timeout=30)
            response.raise_for_status()
            return hashlib.md5(response.content).hexdigest()
        except Exception as e:
            print(f"    ❌ Error hashing inscription {inscription_id}: {e}")
            return None
    
    def hash_all_inscriptions(self):
        """Hash all scraped inscription content"""
        print(f"\n🌐 HASHING INSCRIPTION CONTENT")
        print("=" * 60)
        print(f"Hashing {len(self.verified_inscriptions)} inscriptions...")
        
        for i, inscription_id in enumerate(self.verified_inscriptions):
            print(f"[{i+1}/{len(self.verified_inscriptions)}] Hashing {inscription_id[:20]}...")
            
            content_hash = self.hash_inscription_content(inscription_id)
            if content_hash:
                # Extract txid (remove i0 suffix)
                txid = inscription_id[:-2] if inscription_id.endswith('i0') else inscription_id
                self.inscription_hashes[txid] = content_hash
            
            # Add delay to be respectful to API
            time.sleep(0.2)
        
        print(f"✅ Hashed {len(self.inscription_hashes)} inscriptions")
        
        # Save inscription hashes to markdown file
        self.save_inscription_hashes_to_md()
        
        return True
    
    def save_inscription_hashes_to_md(self):
        """Save inscription hashes to markdown file"""
        try:
            hashes_file = "/Users/NodeRunners/Desktop/Completed Projects/Pepinals/inscription_hashes.md"
            
            with open(hashes_file, 'w') as f:
                f.write("# Inscription Content Hashes\n\n")
                f.write("| TXID | Hash |\n")
                f.write("|------|------|\n")
                
                for txid, hash_value in self.inscription_hashes.items():
                    f.write(f"| {txid} | {hash_value} |\n")
            
            print(f"💾 Saved inscription hashes to: {hashes_file}")
            return True
            
        except Exception as e:
            print(f"❌ Error saving inscription hashes: {e}")
            return False
    
    def extract_number_from_name(self, name):
        """Extract number from name like 'Pixel Pepes #123'"""
        try:
            if '#' in name:
                return int(name.split('#')[1].strip())
        except:
            pass
        return None
    
    def match_inscriptions(self):
        """Match local images with inscription IDs"""
        print(f"\n🔍 MATCHING INSCRIPTIONS")
        print("=" * 60)
        
        matches_found = 0
        missing_local_images = []
        
        for i, entry in enumerate(self.json_data):
            # Handle both JSON structures: direct 'name' field or 'meta.name' field
            name = entry.get('name', '') or entry.get('meta', {}).get('name', '')
            number = self.extract_number_from_name(name)
            
            print(f"\n[{i+1}/{len(self.json_data)}] Processing: {name}")
            
            if number is None:
                print(f"  ❌ Could not extract number from name: {name}")
                continue
            
            if number not in self.local_hashes:
                print(f"  ❌ No local image found for number {number}")
                missing_local_images.append(f"{name} (number: {number})")
                continue
            
            local_hash = self.local_hashes[number]
            print(f"  📁 Local image: {number}.png")
            print(f"  🔢 Local hash: {local_hash}")
            
            # Find matching inscription
            matching_inscription = None
            for txid, inscription_hash in self.inscription_hashes.items():
                if inscription_hash == local_hash:
                    # Find the full inscription ID
                    for inscription_id in self.verified_inscriptions:
                        if inscription_id.startswith(txid):
                            matching_inscription = inscription_id
                            break
                    break
            
            if matching_inscription:
                print(f"  ✅ MATCH FOUND: {matching_inscription}")
                entry['id'] = matching_inscription
                matches_found += 1
            else:
                print(f"  ❌ No matching inscription found")
            
            progress = ((i + 1) / len(self.json_data)) * 100
            print(f"  📊 Progress: {progress:.1f}% | Matches: {matches_found}")
        
        print(f"\n🎯 MATCHING COMPLETE!")
        print(f"✅ Matches found: {matches_found}")
        print(f"❌ No matches: {len(self.json_data) - matches_found}")
        print(f"📊 Success rate: {(matches_found/len(self.json_data)*100):.1f}%")
        
        # Save missing local images to text file
        if missing_local_images:
            self.save_missing_images_report(missing_local_images)
        
        return matches_found
    
    def save_missing_images_report(self, missing_local_images):
        """Save missing local images to a text file"""
        try:
            # Create filename based on output JSON filename
            output_dir = os.path.dirname(self.output_json)
            output_filename = os.path.basename(self.output_json)
            base_name = os.path.splitext(output_filename)[0]
            missing_file = os.path.join(output_dir, f"{base_name}_missing_images.txt")
            
            with open(missing_file, 'w') as f:
                f.write(f"Missing Local Images Report\n")
                f.write(f"Generated: {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write(f"Total missing: {len(missing_local_images)}\n")
                f.write("=" * 50 + "\n\n")
                
                for i, item in enumerate(missing_local_images, 1):
                    f.write(f"{i}. {item}\n")
            
            print(f"📄 Missing images report saved: {missing_file}")
            print(f"📊 Total missing images: {len(missing_local_images)}")
            return True
            
        except Exception as e:
            print(f"❌ Error saving missing images report: {e}")
            return False
    
    def save_output_json(self):
        """Save the final output JSON"""
        print(f"\n💾 SAVING OUTPUT JSON")
        print("=" * 60)
        
        try:
            with open(self.output_json, 'w') as f:
                json.dump(self.json_data, f, indent=2)
            
            print(f"✅ Saved output JSON: {self.output_json}")
            print(f"📊 Total entries: {len(self.json_data)}")
            return True
            
        except Exception as e:
            print(f"❌ Error saving output JSON: {e}")
            return False
    
    def run_analysis(self):
        """Run the complete analysis"""
        try:
            # Get user inputs
            wallet_address = self.get_user_inputs()
            if wallet_address is False:  # User cancelled
                return False
            
            # Setup Selenium only if we need to scrape
            if wallet_address is not None:
                if not self.setup_selenium_driver():
                    return False
            
            try:
                # Load collection JSON
                if not self.load_json_data():
                    return False
                
                # Scrape inscriptions only if we have a wallet address
                if wallet_address is not None:
                    self.verified_inscriptions = self.scrape_inscriptions(wallet_address)
                    if not self.verified_inscriptions:
                        print("❌ No inscriptions found to process")
                        return False
                # If wallet_address is None, we're using existing inscriptions (already loaded)
                
                # Hash local images
                if not self.hash_local_images():
                    return False
                
                # Hash inscription content
                if not self.hash_all_inscriptions():
                    return False
                
                # Match inscriptions
                matches = self.match_inscriptions()
                
                # Save output
                if self.save_output_json():
                    print(f"\n🎉 ANALYSIS COMPLETE!")
                    print(f"✅ Successfully matched {matches} inscriptions")
                    return True
                else:
                    return False
                    
            finally:
                if self.driver:
                    self.driver.quit()
                    print("🔒 Browser closed")
                    
        except KeyboardInterrupt:
            print("\n⏹️  Analysis interrupted by user")
            return False
        except Exception as e:
            print(f"\n❌ Unexpected error: {e}")
            return False

def main():
    """Main function"""
    analyzer = EnhancedInscriptionAnalyzer()
    success = analyzer.run_analysis()
    
    if success:
        print("\n🎉 Enhanced Inscription Analyzer completed successfully!")
    else:
        print("\n❌ Analysis failed or was interrupted")

if __name__ == "__main__":
    main()
