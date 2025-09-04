#!/usr/bin/env python3
"""
Script to populate vendor return policies, delivery times, and warranty info
to match the data shown in DBeaver screenshot
"""

import sys
import os
sys.path.append('.')

from app.db.database import SessionLocal
from app.db.models import Vendor
from sqlalchemy import text

# Vendor-specific policies based on DBeaver screenshot
VENDOR_POLICIES = {
    "Ajio": {
        "return_policy": "15-day return",
        "delivery_time": "2-3 business days", 
        "warranty_info": "Standard warranty"
    },
    "Myntra": {
        "return_policy": "30-day return policy",
        "delivery_time": "3-5 business days",
        "warranty_info": "1 year warranty"
    },
    "Zara India": {
        "return_policy": "30-day return policy", 
        "delivery_time": "3-5 business days",
        "warranty_info": "Standard return policy"
    },
    "Nykaa Fashion": {
        "return_policy": "15-day return",
        "delivery_time": "4-6 business days", 
        "warranty_info": "Standard warranty"
    },
    "Amazon India": {
        "return_policy": "7-day return",
        "delivery_time": "1-2 business days",
        "warranty_info": "1 year warranty"
    },
    "Flipkart": {
        "return_policy": "7-day return",
        "delivery_time": "2-4 days",
        "warranty_info": "Extended warranty options"
    },
    "Snapdeal": {
        "return_policy": "10-day return",
        "delivery_time": "3-6 business days",
        "warranty_info": "Standard policy"
    },
    "Mattel Official Store": {
        "return_policy": "7-day return policy",
        "delivery_time": "5-7 business days",
        "warranty_info": "1 year manufacturer warranty"
    }
}

def update_vendor_policies():
    """Update vendor return policies in the database"""
    db = SessionLocal()
    
    try:
        print("🔄 Updating vendor return policies...")
        
        # Get all vendors that need updating
        vendors = db.query(Vendor).all()
        
        updated_count = 0
        
        for vendor in vendors:
            vendor_name = vendor.name
            
            # Check if we have policies for this vendor
            if vendor_name in VENDOR_POLICIES:
                policies = VENDOR_POLICIES[vendor_name]
                
                # Update the vendor with proper policies
                vendor.return_policy = policies["return_policy"]
                vendor.delivery_time = policies["delivery_time"] 
                vendor.warranty_info = policies["warranty_info"]
                
                print(f"✅ Updated {vendor_name}:")
                print(f"   Return Policy: {vendor.return_policy}")
                print(f"   Delivery Time: {vendor.delivery_time}")
                print(f"   Warranty Info: {vendor.warranty_info}")
                print()
                
                updated_count += 1
            else:
                print(f"⚠️ No policies defined for {vendor_name}")
        
        # Commit all changes
        db.commit()
        print(f"🎉 Successfully updated {updated_count} vendors with proper return policies!")
        
    except Exception as e:
        print(f"❌ Error updating vendor policies: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    update_vendor_policies()
