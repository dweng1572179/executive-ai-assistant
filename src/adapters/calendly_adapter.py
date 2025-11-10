"""
Calendly Adapter - Generate Calendly scheduling links

Integrates with Calendly API to:
- Get user's Calendly scheduling link
- Create one-off meeting links
- List event types
- Get availability

Docs: https://developer.calendly.com/api-docs
"""

import os
import requests
from typing import Dict, List, Optional


class CalendlyAdapter:
    """Calendly API integration for scheduling links."""

    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize Calendly adapter.

        Args:
            api_key: Calendly API key (or read from CALENDLY_API_KEY env var)
        """
        self.api_key = api_key or os.getenv("CALENDLY_API_KEY", "")
        self.base_url = "https://api.calendly.com"
        self.user_uri = None
        self.default_event_type_uri = None
        self.scheduling_link = None
        self.connected = False

    def connect(self) -> bool:
        """
        Connect to Calendly API and fetch user info.

        Returns:
            True if connected successfully
        """
        if not self.api_key:
            print("⚠️  CalendlyAdapter: No API key found")
            print("   Set CALENDLY_API_KEY environment variable")
            print("   Get your key from: https://calendly.com/integrations/api_webhooks")
            return False

        try:
            # Get current user info
            response = self._api_request("GET", "/users/me")

            if response.status_code == 200:
                data = response.json()
                user = data.get("resource", {})

                self.user_uri = user.get("uri")
                self.scheduling_link = user.get("scheduling_url")

                print(f"📅 CalendlyAdapter: Connected")
                print(f"   Scheduling link: {self.scheduling_link}")

                # Fetch event types (meeting types)
                self._load_event_types()

                self.connected = True
                return True
            else:
                print(f"❌ CalendlyAdapter: Authentication failed - {response.status_code}")
                print(f"   Error: {response.text}")
                return False

        except Exception as e:
            print(f"❌ CalendlyAdapter: Connection failed - {e}")
            return False

    def _api_request(self, method: str, endpoint: str, **kwargs) -> requests.Response:
        """
        Make authenticated API request to Calendly.

        Args:
            method: HTTP method (GET, POST, etc.)
            endpoint: API endpoint (e.g., /users/me)
            **kwargs: Additional request parameters

        Returns:
            Response object
        """
        url = f"{self.base_url}{endpoint}"

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        return requests.request(method, url, headers=headers, **kwargs)

    def _load_event_types(self):
        """Load user's event types (meeting types) from Calendly."""
        if not self.user_uri:
            return

        try:
            response = self._api_request("GET", "/event_types", params={"user": self.user_uri})

            if response.status_code == 200:
                data = response.json()
                event_types = data.get("collection", [])

                if event_types:
                    # Use first active event type as default
                    for event_type in event_types:
                        if event_type.get("active"):
                            self.default_event_type_uri = event_type.get("uri")
                            default_name = event_type.get("name", "Default")
                            default_duration = event_type.get("duration", 30)
                            print(f"   Default event type: {default_name} ({default_duration} min)")
                            break

                print(f"   Found {len(event_types)} event types")

        except Exception as e:
            print(f"⚠️  CalendlyAdapter: Failed to load event types - {e}")

    def get_scheduling_link(self, event_type: Optional[str] = None) -> Optional[str]:
        """
        Get Calendly scheduling link.

        Args:
            event_type: Optional specific event type URI

        Returns:
            Scheduling URL or None
        """
        if not self.connected:
            print("❌ CalendlyAdapter: Not connected")
            return None

        if event_type:
            # Return link for specific event type
            # Event type URI format: https://api.calendly.com/event_types/{UUID}
            # Scheduling link: https://calendly.com/your-username/event-slug
            # We need to construct the public link from the event type
            try:
                response = self._api_request("GET", event_type)
                if response.status_code == 200:
                    data = response.json()
                    event = data.get("resource", {})
                    return event.get("scheduling_url")
            except Exception as e:
                print(f"⚠️  CalendlyAdapter: Failed to get event type link - {e}")

        # Return default scheduling link
        return self.scheduling_link

    def create_one_off_link(
        self,
        duration_minutes: int = 30,
        title: Optional[str] = None,
        location_type: str = "google_meet"
    ) -> Optional[str]:
        """
        Create a one-off meeting link (single-use scheduling link).

        Args:
            duration_minutes: Meeting duration (15, 30, 45, or 60)
            title: Optional custom meeting title
            location_type: 'google_meet', 'zoom', 'physical', or 'custom'

        Returns:
            One-off scheduling URL or None

        NOTE: This requires Calendly Professional plan or higher
        """
        if not self.connected:
            print("❌ CalendlyAdapter: Not connected")
            return None

        if not self.user_uri:
            print("❌ CalendlyAdapter: No user URI available")
            return None

        try:
            # Prepare request payload
            location_config = self._get_location_config(location_type)

            payload = {
                "max_event_count": 1,  # One-off link
                "owner": self.user_uri,
                "owner_type": "User",
                "pooling_type": "round_robin",
                "single_use": True,
                "event_settings": {
                    "duration": duration_minutes,
                }
            }

            if title:
                payload["event_settings"]["name"] = title

            if location_config:
                payload["event_settings"]["location"] = location_config

            # Create scheduling link
            response = self._api_request("POST", "/scheduling_links", json=payload)

            if response.status_code == 201:
                data = response.json()
                link_resource = data.get("resource", {})
                booking_url = link_resource.get("booking_url")

                print(f"✅ CalendlyAdapter: Created one-off link ({duration_minutes} min)")
                return booking_url
            else:
                error_data = response.json()
                error_msg = error_data.get("message", "Unknown error")
                print(f"❌ CalendlyAdapter: Failed to create one-off link - {error_msg}")
                print(f"   Status: {response.status_code}")

                # Check if it's a plan limitation
                if "upgrade" in error_msg.lower() or "plan" in error_msg.lower():
                    print("   NOTE: One-off links require Calendly Professional plan or higher")
                    print("   Falling back to default scheduling link")
                    return self.scheduling_link

                return None

        except Exception as e:
            print(f"❌ CalendlyAdapter: Exception creating one-off link - {e}")
            # Graceful fallback to default scheduling link
            return self.scheduling_link

    def _get_location_config(self, location_type: str) -> Optional[Dict]:
        """
        Get location configuration for Calendly event.

        Args:
            location_type: 'google_meet', 'zoom', 'physical', or 'custom'

        Returns:
            Location config dict or None
        """
        location_configs = {
            "google_meet": {"kind": "google_conference"},
            "zoom": {"kind": "zoom"},
            "physical": {"kind": "physical", "location": "TBD"},
            "custom": None,  # Use Calendly default
        }

        return location_configs.get(location_type)

    def get_event_types(self) -> List[Dict]:
        """
        Get all event types (meeting types) for the user.

        Returns:
            List of event type dicts with 'name', 'duration', 'uri', 'scheduling_url'
        """
        if not self.connected or not self.user_uri:
            print("❌ CalendlyAdapter: Not connected")
            return []

        try:
            response = self._api_request("GET", "/event_types", params={"user": self.user_uri})

            if response.status_code == 200:
                data = response.json()
                event_types = data.get("collection", [])

                # Parse event types
                parsed_types = []
                for event_type in event_types:
                    if event_type.get("active"):
                        parsed_types.append({
                            "name": event_type.get("name"),
                            "duration": event_type.get("duration"),
                            "uri": event_type.get("uri"),
                            "scheduling_url": event_type.get("scheduling_url"),
                            "slug": event_type.get("slug"),
                        })

                return parsed_types

        except Exception as e:
            print(f"❌ CalendlyAdapter: Failed to get event types - {e}")
            return []

    def smart_link_selection(self, context: Dict) -> str:
        """
        Intelligently choose which Calendly link to use based on context.

        Args:
            context: Dict with 'duration_minutes', 'meeting_type', 'urgency', etc.

        Returns:
            Best scheduling link for the context
        """
        if not self.connected:
            return self.scheduling_link or ""

        duration = context.get("duration_minutes", 30)
        meeting_type = context.get("meeting_type", "").lower()

        # Try to match event type by duration or name
        event_types = self.get_event_types()

        # Match by meeting type keywords
        type_keywords = {
            "quick": ["quick", "15", "chat", "brief"],
            "standard": ["30", "call", "meeting", "standard"],
            "deep_dive": ["45", "60", "deep", "detailed", "workshop"],
        }

        for event_type in event_types:
            name = event_type.get("name", "").lower()

            # Check if meeting type matches
            for keyword_type, keywords in type_keywords.items():
                if any(kw in meeting_type for kw in keywords):
                    if any(kw in name for kw in keywords):
                        return event_type.get("scheduling_url", self.scheduling_link)

            # Match by duration
            if event_type.get("duration") == duration:
                return event_type.get("scheduling_url", self.scheduling_link)

        # Default: use general scheduling link
        return self.scheduling_link

    def format_scheduling_message(self, scheduling_link: str, context: Optional[Dict] = None) -> str:
        """
        Format a nice message with Calendly link for email drafts.

        Args:
            scheduling_link: Calendly scheduling URL
            context: Optional context (meeting purpose, etc.)

        Returns:
            Formatted message string
        """
        if not scheduling_link:
            return ""

        message = "\n\nYou can book a time directly on my calendar:\n"
        message += f"{scheduling_link}"

        if context and context.get("meeting_purpose"):
            purpose = context["meeting_purpose"]
            message = f"\n\nI'd love to discuss {purpose}. " + message

        return message
