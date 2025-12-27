"""
enhanced_trip_validator.py - Advanced validation and transformation for trip data

Provides:
- Location validation and geocoding
- Price validation and standardization
- Transport type normalization
- Comprehensive error reporting
- Data quality scoring
"""

from typing import Dict, Any, Optional, Tuple
from datetime import datetime, timedelta
import re

# Common Indian cities and their states
CITIES_STATES = {
    "delhi": "Delhi",
    "mumbai": "Maharashtra",
    "bangalore": "Karnataka",
    "hyderabad": "Telangana",
    "jaipur": "Rajasthan",
    "pune": "Maharashtra",
    "goa": "Goa",
    "kolkata": "West Bengal",
    "noida": "Uttar Pradesh",
    "gurugram": "Haryana",
    "chandigarh": "Chandigarh",
    "lucknow": "Uttar Pradesh",
    "ahmedabad": "Gujarat",
    "surat": "Gujarat",
    "vadodara": "Gujarat",
    "indore": "Madhya Pradesh",
    "bhopal": "Madhya Pradesh",
    "nagpur": "Maharashtra",
    "nashik": "Maharashtra",
    "aurangabad": "Maharashtra",
    "coimbatore": "Tamil Nadu",
    "salem": "Tamil Nadu",
    "tiruppur": "Tamil Nadu",
    "kottayam": "Kerala",
    "kochin": "Kerala",
    "thiruvananthapuram": "Kerala",
    "agra": "Uttar Pradesh",
    "mathura": "Uttar Pradesh",
    "varanasi": "Uttar Pradesh",
    "udaipur": "Rajasthan",
    "jodhpur": "Rajasthan",
    "bikaner": "Rajasthan",
}

TRANSPORT_TYPES = {
    "car": ["car", "sedan", "suv", "hatchback", "auto", "taxi", "cabs"],
    "bike": ["bike", "motorcycle", "scooter", "two wheeler"],
    "bus": ["bus", "coach", "minibus", "van"],
    "train": ["train", "railway"],
    "flight": ["flight", "air", "airplane", "flight"],
}

PACKAGE_SIZES = {
    "small": ["small", "s", "tiny", "compact"],
    "medium": ["medium", "m", "normal"],
    "large": ["large", "l", "big", "xl"],
}

class TripValidator:
    """Validates and enhances trip data"""
    
    @staticmethod
    def validate_location(location: Optional[str]) -> Tuple[bool, Optional[str], Optional[str]]:
        """
        Validate and normalize location to city, state format
        Returns: (is_valid, city, state)
        """
        if not location:
            return False, None, None
        
        location_lower = location.lower().strip()
        
        # Direct match in our database
        for city_name, state in CITIES_STATES.items():
            if city_name in location_lower:
                return True, city_name.title(), state
        
        # Try to extract from comma-separated format
        parts = [p.strip() for p in location.split(",")]
        if len(parts) >= 1:
            potential_city = parts[0].lower()
            for city_name, state in CITIES_STATES.items():
                if city_name in potential_city:
                    return True, parts[0].title(), state
        
        # Unknown location - return as-is but mark as unvalidated
        return True, location, None
    
    @staticmethod
    def validate_date(date_str: Optional[str]) -> Tuple[bool, Optional[str]]:
        """
        Validate and normalize date format
        Accepts: YYYY-MM-DD, DD/MM/YYYY, natural language
        Returns: (is_valid, normalized_iso_date)
        """
        if not date_str:
            return False, None
        
        date_str = date_str.strip().lower()
        
        # Try common formats
        formats = [
            "%Y-%m-%d",  # 2025-12-15
            "%d-%m-%Y",  # 15-12-2025
            "%d/%m/%Y",  # 15/12/2025
            "%Y/%m/%d",  # 2025/12/15
            "%d.%m.%Y",  # 15.12.2025
        ]
        
        for fmt in formats:
            try:
                parsed = datetime.strptime(date_str, fmt)
                return True, parsed.strftime("%Y-%m-%d")
            except ValueError:
                continue
        
        # Try natural language
        today = datetime.now().date()
        
        if "today" in date_str:
            return True, today.isoformat()
        elif "tomorrow" in date_str:
            return True, (today + timedelta(days=1)).isoformat()
        elif "next week" in date_str:
            return True, (today + timedelta(days=7)).isoformat()
        elif "next month" in date_str:
            return True, (today + timedelta(days=30)).isoformat()
        
        # Try to extract day and month references
        month_names = {
            "january": 1, "february": 2, "march": 3, "april": 4,
            "may": 5, "june": 6, "july": 7, "august": 8,
            "september": 9, "october": 10, "november": 11, "december": 12
        }
        
        for month_name, month_num in month_names.items():
            if month_name in date_str:
                # Try to find day number
                day_match = re.search(r'\b(\d{1,2})\b', date_str)
                if day_match:
                    day = int(day_match.group(1))
                    year = today.year
                    # If month is in future, keep year; otherwise next year
                    if month_num < today.month:
                        year = today.year + 1
                    try:
                        parsed = datetime(year, month_num, day)
                        return True, parsed.date().isoformat()
                    except ValueError:
                        pass
        
        # Could not parse - return False
        return False, None
    
    @staticmethod
    def validate_weight(weight: Optional[float]) -> Tuple[bool, Optional[float]]:
        """Validate weight in kg"""
        if weight is None:
            return False, None
        
        try:
            w = float(weight)
            if w <= 0 or w > 10000:  # Reasonable bounds
                return False, None
            return True, round(w, 2)
        except (ValueError, TypeError):
            return False, None
    
    @staticmethod
    def validate_price(price: Optional[float]) -> Tuple[bool, Optional[float]]:
        """Validate price per kg"""
        if price is None:
            return False, None
        
        try:
            p = float(price)
            if p < 0 or p > 100000:  # Reasonable bounds
                return False, None
            return True, round(p, 2)
        except (ValueError, TypeError):
            return False, None
    
    @staticmethod
    def normalize_transport_type(transport: Optional[str]) -> Optional[str]:
        """Normalize transport type to standard values"""
        if not transport:
            return None
        
        transport_lower = transport.lower().strip()
        
        for standard_type, aliases in TRANSPORT_TYPES.items():
            for alias in aliases:
                if alias in transport_lower:
                    return standard_type
        
        return transport  # Return as-is if no match
    
    @staticmethod
    def normalize_package_size(size: Optional[str]) -> Optional[str]:
        """Normalize package size to standard values"""
        if not size:
            return None
        
        size_lower = size.lower().strip()
        
        for standard_size, aliases in PACKAGE_SIZES.items():
            for alias in aliases:
                if alias in size_lower:
                    return standard_size
        
        return size  # Return as-is if no match
    
    @staticmethod
    def calculate_data_quality_score(trip_data: Dict[str, Any]) -> float:
        """
        Calculate data quality score (0-100)
        Higher score = more complete and valid data
        """
        score = 0
        max_score = 0
        
        # Check required fields
        required_fields = {
            "start_location": 20,
            "end_location": 20,
            "departure_date": 15,
            "available_space_kg": 15,
            "price_per_kg": 15,
            "transport_type": 15,
        }
        
        for field, points in required_fields.items():
            max_score += points
            if field in trip_data and trip_data[field]:
                score += points
        
        # Check optional fields
        optional_fields = {
            "arrival_date": 5,
            "vehicle_details": 5,
            "description": 5,
            "max_package_size": 5,
            "contact_name": 5,
            "contact_phone": 5,
        }
        
        for field, points in optional_fields.items():
            max_score += points
            if field in trip_data and trip_data[field]:
                score += points
        
        if max_score == 0:
            return 0.0
        
        percentage = (score / max_score) * 100
        return round(percentage, 2)
    
    @staticmethod
    def validate_and_enhance(trip_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Comprehensive validation and enhancement of trip data
        Returns enhanced data with validation status
        """
        enhanced = {
            "original_data": trip_data.copy(),
            "validated_data": {},
            "validation_errors": [],
            "validation_warnings": [],
            "quality_score": 0.0
        }
        
        # Validate and normalize location fields
        valid, city, state = TripValidator.validate_location(trip_data.get("start_location"))
        enhanced["validated_data"]["start_location"] = city or trip_data.get("start_location")
        if state:
            enhanced["validated_data"]["start_state"] = state
        if not valid:
            enhanced["validation_warnings"].append("Start location could not be validated")
        
        valid, city, state = TripValidator.validate_location(trip_data.get("end_location"))
        enhanced["validated_data"]["end_location"] = city or trip_data.get("end_location")
        if state:
            enhanced["validated_data"]["end_state"] = state
        if not valid:
            enhanced["validation_warnings"].append("End location could not be validated")
        
        # Validate dates
        valid, iso_date = TripValidator.validate_date(trip_data.get("departure_date"))
        if valid:
            enhanced["validated_data"]["departure_date"] = iso_date
        else:
            enhanced["validation_errors"].append("Invalid departure date format")
        
        if trip_data.get("arrival_date"):
            valid, iso_date = TripValidator.validate_date(trip_data.get("arrival_date"))
            if valid:
                enhanced["validated_data"]["arrival_date"] = iso_date
        
        # Validate weights
        valid, weight = TripValidator.validate_weight(trip_data.get("available_space_kg"))
        if valid:
            enhanced["validated_data"]["available_space_kg"] = weight
        else:
            enhanced["validation_errors"].append("Invalid available space weight")
        
        # Validate prices
        valid, price = TripValidator.validate_price(trip_data.get("price_per_kg"))
        if valid:
            enhanced["validated_data"]["price_per_kg"] = price
        else:
            enhanced["validation_errors"].append("Invalid price per kg")
        
        # Normalize transport type
        transport = TripValidator.normalize_transport_type(trip_data.get("transport_type"))
        if transport:
            enhanced["validated_data"]["transport_type"] = transport
        
        # Normalize package size
        size = TripValidator.normalize_package_size(trip_data.get("max_package_size"))
        if size:
            enhanced["validated_data"]["max_package_size"] = size
        
        # Copy text fields
        for field in ["vehicle_details", "description", "contact_name", "contact_phone", "intent"]:
            if field in trip_data and trip_data[field]:
                enhanced["validated_data"][field] = trip_data[field]
        
        # Calculate quality score
        enhanced["quality_score"] = TripValidator.calculate_data_quality_score(
            enhanced["validated_data"]
        )
        
        return enhanced


# Example usage
if __name__ == "__main__":
    sample_trip = {
        "intent": "post_trip",
        "start_location": "Noida",
        "end_location": "Jaipur",
        "departure_date": "2025-12-15 morning",
        "available_space_kg": 50,
        "price_per_kg": 100,
        "transport_type": "car",
        "vehicle_details": "Silver Honda Civic",
        "description": "AC, comfortable ride",
        "max_package_size": "large"
    }
    
    validator = TripValidator()
    result = validator.validate_and_enhance(sample_trip)
    
    print("Validation Result:")
    print(f"Quality Score: {result['quality_score']}/100")
    print(f"Validated Data: {result['validated_data']}")
    if result['validation_errors']:
        print(f"Errors: {result['validation_errors']}")
    if result['validation_warnings']:
        print(f"Warnings: {result['validation_warnings']}")
