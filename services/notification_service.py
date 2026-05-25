import os
from database.db_helper import get_emergency_contacts, log_activity

class NotificationService:
    def __init__(self):
        # In a real production app, you would add Twilio or SendGrid API keys here
        self.twilio_enabled = False 
        
    def send_emergency_alert(self, event_type, description):
        """
        Sends an alert to all emergency contacts.
        """
        contacts = get_emergency_contacts()
        if not contacts:
            print("⚠️ No emergency contacts found to notify.")
            return False
            
        print(f"\n--- 🚨 EMERGENCY ALERT TRIGGERED: {event_type.upper()} ---")
        print(f"Description: {description}")
        
        success_count = 0
        for contact in contacts:
            name = contact['name']
            phone = contact.get('phone')
            
            if phone:
                # SIMULATION: In a real app, you'd call Twilio API here
                print(f"📱 [SIMULATED SMS] Sent to {name} ({phone}): 'EMERGENCY! {description}. Please check the app dashboard immediately.'")
                success_count += 1
            else:
                print(f"⚠️ Contact {name} has no phone number.")
                
        print("--- END OF ALERT ---\n")
        
        # Log the global notification action
        log_activity('notification', f"Emergency alerts sent to {success_count} contacts.", 'info')
        
        return success_count > 0

# Global instance
notification_service = NotificationService()
