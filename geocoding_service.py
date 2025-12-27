"""
geocoding_service.py - Location geocoding and validation

Provides:
- Coordinates lookup for cities
- Distance calculations
- Location validation
- Caching to reduce API calls
"""

from typing import Dict, Optional, Tuple
import math
from functools import lru_cache

# Pre-loaded coordinates for major Indian cities
CITY_COORDINATES = {
    "delhi": {"lat": 28.7041, "lon": 77.1025},
    "mumbai": {"lat": 19.0760, "lon": 72.8777},
    "bangalore": {"lat": 12.9716, "lon": 77.5946},
    "hyderabad": {"lat": 17.3850, "lon": 78.4867},
    "jaipur": {"lat": 26.9124, "lon": 75.7873},
    "pune": {"lat": 18.5204, "lon": 73.8567},
    "goa": {"lat": 15.3004, "lon": 73.8305},
    "kolkata": {"lat": 22.5726, "lon": 88.3639},
    "noida": {"lat": 28.5355, "lon": 77.3910},
    "gurugram": {"lat": 28.4595, "lon": 77.0266},
    "chandigarh": {"lat": 30.7333, "lon": 76.8277},
    "lucknow": {"lat": 26.8467, "lon": 80.9462},
    "ahmedabad": {"lat": 23.0225, "lon": 72.5714},
    "surat": {"lat": 21.1458, "lon": 72.8479},
    "vadodara": {"lat": 22.3072, "lon": 73.1812},
    "indore": {"lat": 22.7196, "lon": 75.8577},
    "bhopal": {"lat": 23.1815, "lon": 79.9864},
    "nagpur": {"lat": 21.1458, "lon": 79.0882},
    "nashik": {"lat": 19.9975, "lon": 73.7898},
    "aurangabad": {"lat": 19.8762, "lon": 75.3433},
    "coimbatore": {"lat": 11.0026, "lon": 76.7855},
    "salem": {"lat": 11.6643, "lon": 78.1460},
    "tiruppur": {"lat": 11.3410, "lon": 77.3410},
    "kottayam": {"lat": 9.5941, "lon": 76.5204},
    "kochin": {"lat": 9.9312, "lon": 76.2673},
    "thiruvananthapuram": {"lat": 8.5241, "lon": 76.9366},
    "agra": {"lat": 27.1767, "lon": 78.0081},
    "mathura": {"lat": 27.4924, "lon": 77.6737},
    "varanasi": {"lat": 25.3176, "lon": 82.9789},
    "udaipur": {"lat": 24.5854, "lon": 73.7125},
    "jodhpur": {"lat": 26.2389, "lon": 73.0243},
    "bikaner": {"lat": 28.0229, "lon": 71.8228},
    "ranchi": {"lat": 23.3441, "lon": 85.3096},
    "patna": {"lat": 25.5941, "lon": 85.1376},
    "bhubaneswar": {"lat": 20.2961, "lon": 85.8245},
    "guwahati": {"lat": 26.1445, "lon": 91.7362},
}

class GeocodingService:
    """Handle location geocoding and distance calculations"""
    
    @staticmethod
    @lru_cache(maxsize=256)
    def get_coordinates(location: str) -> Optional[Dict[str, float]]:
        """
        Get latitude and longitude for a location
        Returns: {"lat": float, "lon": float} or None
        """
        location_lower = location.lower().strip()
        
        # Direct match
        if location_lower in CITY_COORDINATES:
            return CITY_COORDINATES[location_lower]
        
        # Fuzzy match
        for city, coords in CITY_COORDINATES.items():
            if city in location_lower or location_lower in city:
                return coords
        
        return None
    
    @staticmethod
    def validate_route(start_location: str, end_location: str) -> Tuple[bool, Optional[str]]:
        """
        Validate that start and end locations are different and valid
        Returns: (is_valid, error_message)
        """
        if not start_location or not end_location:
            return False, "Start and end locations are required"
        
        start_lower = start_location.lower().strip()
        end_lower = end_location.lower().strip()
        
        if start_lower == end_lower:
            return False, "Start and end locations cannot be the same"
        
        start_coords = GeocodingService.get_coordinates(start_location)
        end_coords = GeocodingService.get_coordinates(end_location)
        
        if not start_coords:
            return False, f"Start location '{start_location}' not found in database"
        
        if not end_coords:
            return False, f"End location '{end_location}' not found in database"
        
        return True, None
    
    @staticmethod
    def calculate_distance(start_location: str, end_location: str) -> Optional[float]:
        """
        Calculate distance between two locations in kilometers
        Uses Haversine formula for great-circle distance
        Returns: distance in km or None if coordinates not found
        """
        start_coords = GeocodingService.get_coordinates(start_location)
        end_coords = GeocodingService.get_coordinates(end_location)
        
        if not start_coords or not end_coords:
            return None
        
        # Haversine formula
        R = 6371  # Earth's radius in kilometers
        
        lat1 = math.radians(start_coords["lat"])
        lon1 = math.radians(start_coords["lon"])
        lat2 = math.radians(end_coords["lat"])
        lon2 = math.radians(end_coords["lon"])
        
        dlat = lat2 - lat1
        dlon = lon2 - lon1
        
        a = (math.sin(dlat / 2) ** 2 +
             math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2)
        
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
        distance = R * c
        
        return round(distance, 2)
    
    @staticmethod
    def estimate_travel_time_hours(distance_km: float, transport_type: str) -> Optional[float]:
        """
        Estimate travel time in hours based on distance and transport type
        Based on average Indian speeds for each transport type
        """
        if distance_km is None:
            return None
        
        # Average speeds (km/h) for different transport types in India
        avg_speeds = {
            "car": 60,      # ~60 km/h average (mixed highway/city)
            "bike": 50,     # ~50 km/h average
            "bus": 40,      # ~40 km/h average (stops included)
            "train": 60,    # ~60 km/h average
            "flight": 500,  # ~500 km/h
        }
        
        speed = avg_speeds.get(transport_type.lower(), 50)
        time_hours = distance_km / speed
        
        return round(time_hours, 2)
    
    @staticmethod
    def validate_dates_for_route(
        distance_km: Optional[float],
        departure_date: str,
        arrival_date: Optional[str],
        transport_type: str
    ) -> Tuple[bool, Optional[str]]:
        """
        Validate that arrival date makes sense for the distance and transport type
        Returns: (is_valid, error_message)
        """
        if not distance_km or not departure_date:
            return True, None  # Can't validate without data
        
        if not arrival_date:
            return True, None  # Arrival date is optional
        
        try:
            from datetime import datetime
            
            dep_date = datetime.fromisoformat(departure_date).date()
            arr_date = datetime.fromisoformat(arrival_date).date()
            
            if arr_date < dep_date:
                return False, "Arrival date cannot be before departure date"
            
            # Estimate minimum travel time
            estimated_hours = GeocodingService.estimate_travel_time_hours(
                distance_km, transport_type
            )
            
            if estimated_hours is None:
                return True, None
            
            # Allow some buffer for stops, rest, etc.
            min_days = max(1, estimated_hours / 24)
            actual_days = (arr_date - dep_date).days
            
            if actual_days < min_days:
                return False, (
                    f"Travel time too short. Minimum {min_days:.1f} days needed "
                    f"for {distance_km} km by {transport_type}"
                )
            
            return True, None
            
        except (ValueError, AttributeError):
            return True, None  # Can't validate invalid date format
    
    @staticmethod
    def estimate_trip_cost(
        distance_km: Optional[float],
        price_per_kg: Optional[float],
        available_space_kg: Optional[float]
    ) -> Optional[float]:
        """
        Estimate maximum trip revenue based on distance, space, and price
        Returns: estimated revenue in rupees
        """
        if not all([distance_km, price_per_kg, available_space_kg]):
            return None
        
        # Revenue = space_available * price_per_kg
        revenue = available_space_kg * price_per_kg
        return round(revenue, 2)


# Example usage
if __name__ == "__main__":
    service = GeocodingService()
    
    # Test distance calculation
    distance = service.calculate_distance("Delhi", "Mumbai")
    print(f"Distance Delhi to Mumbai: {distance} km")
    
    # Test travel time
    time_hours = service.estimate_travel_time_hours(distance, "car")
    print(f"Estimated car travel time: {time_hours} hours")
    
    # Test route validation
    valid, error = service.validate_route("Delhi", "Mumbai")
    print(f"Route validation: {valid} - {error}")
    
    # Test cost estimation
    cost = service.estimate_trip_cost(distance, 100, 50)
    print(f"Estimated trip revenue: ₹{cost}")
