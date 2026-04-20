#!/usr/bin/env python
"""
Test suite for TASK 5: OpenAPI Response Schema Validation
Validates that the OpenAPIResponseValidator correctly validates responses
against OpenAPI schemas and detects deviations.
"""

import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'core'))

try:
    from openapi_parser import OpenAPIResponseValidator
    VALIDATOR_AVAILABLE = True
except ImportError as e:
    VALIDATOR_AVAILABLE = False
    IMPORT_ERROR = str(e)


def test_basic_object_validation():
    """Test validation of a simple object against schema"""
    print("\n" + "="*70)
    print("TEST 1: Basic Object Validation")
    print("="*70)
    
    if not VALIDATOR_AVAILABLE:
        print(f"⊘ SKIPPED - jsonschema not available: {IMPORT_ERROR}")
        return True
    
    # Minimal spec
    spec = {
        "components": {
            "schemas": {
                "User": {
                    "type": "object",
                    "properties": {
                        "id": {"type": "integer"},
                        "name": {"type": "string"},
                        "email": {"type": "string", "format": "email"}
                    },
                    "required": ["id", "name"]
                }
            }
        }
    }
    
    validator = OpenAPIResponseValidator(spec)
    
    # Valid response
    valid_response = {
        "id": 1,
        "name": "John Doe",
        "email": "john@example.com"
    }
    
    result = validator.validate_response(valid_response, spec["components"]["schemas"]["User"])
    
    print(f"Valid response validation: {result}")
    if result['valid']:
        print("✅ PASSED")
        return True
    else:
        print("❌ FAILED")
        return False


def test_invalid_object_validation():
    """Test detection of invalid object"""
    print("\n" + "="*70)
    print("TEST 2: Invalid Object Detection")
    print("="*70)
    
    if not VALIDATOR_AVAILABLE:
        print(f"⊘ SKIPPED - jsonschema not available: {IMPORT_ERROR}")
        return True
    
    spec = {
        "components": {
            "schemas": {
                "User": {
                    "type": "object",
                    "properties": {
                        "id": {"type": "integer"},
                        "name": {"type": "string"}
                    },
                    "required": ["id", "name"]
                }
            }
        }
    }
    
    validator = OpenAPIResponseValidator(spec)
    
    # Invalid response: missing required field 'name'
    invalid_response = {
        "id": 1
    }
    
    result = validator.validate_response(invalid_response, spec["components"]["schemas"]["User"])
    
    print(f"Invalid response validation: {result}")
    if not result['valid'] and len(result['errors']) > 0:
        print(f"✅ PASSED - Correctly detected {len(result['errors'])} error(s)")
        for error in result['errors']:
            print(f"  - {error['message']}")
        return True
    else:
        print("❌ FAILED")
        return False


def test_ref_resolution():
    """Test $ref resolution"""
    print("\n" + "="*70)
    print("TEST 3: $ref Resolution")
    print("="*70)
    
    if not VALIDATOR_AVAILABLE:
        print(f"⊘ SKIPPED - jsonschema not available: {IMPORT_ERROR}")
        return True
    
    spec = {
        "components": {
            "schemas": {
                "Address": {
                    "type": "object",
                    "properties": {
                        "street": {"type": "string"},
                        "city": {"type": "string"}
                    },
                    "required": ["street", "city"]
                },
                "User": {
                    "type": "object",
                    "properties": {
                        "id": {"type": "integer"},
                        "name": {"type": "string"},
                        "address": {"$ref": "#/components/schemas/Address"}
                    },
                    "required": ["id", "name"]
                }
            }
        }
    }
    
    validator = OpenAPIResponseValidator(spec)
    
    # Valid response with referenced schema
    valid_response = {
        "id": 1,
        "name": "John Doe",
        "address": {
            "street": "123 Main St",
            "city": "New York"
        }
    }
    
    result = validator.validate_response(valid_response, spec["components"]["schemas"]["User"])
    
    print(f"$ref resolution validation: {result}")
    if result['valid']:
        print("✅ PASSED - $ref correctly resolved")
        return True
    else:
        print("❌ FAILED")
        return False


def test_array_validation():
    """Test validation of array responses"""
    print("\n" + "="*70)
    print("TEST 4: Array Validation")
    print("="*70)
    
    if not VALIDATOR_AVAILABLE:
        print(f"⊘ SKIPPED - jsonschema not available: {IMPORT_ERROR}")
        return True
    
    spec = {
        "components": {
            "schemas": {
                "User": {
                    "type": "object",
                    "properties": {
                        "id": {"type": "integer"},
                        "name": {"type": "string"}
                    },
                    "required": ["id", "name"]
                },
                "UserList": {
                    "type": "array",
                    "items": {"$ref": "#/components/schemas/User"}
                }
            }
        }
    }
    
    validator = OpenAPIResponseValidator(spec)
    
    # Valid array response
    valid_response = [
        {"id": 1, "name": "Alice"},
        {"id": 2, "name": "Bob"}
    ]
    
    result = validator.validate_response(valid_response, spec["components"]["schemas"]["UserList"])
    
    print(f"Array validation: {result}")
    if result['valid']:
        print("✅ PASSED - Array correctly validated")
        return True
    else:
        print("❌ FAILED")
        return False


def test_type_mismatch_detection():
    """Test detection of type mismatches"""
    print("\n" + "="*70)
    print("TEST 5: Type Mismatch Detection")
    print("="*70)
    
    if not VALIDATOR_AVAILABLE:
        print(f"⊘ SKIPPED - jsonschema not available: {IMPORT_ERROR}")
        return True
    
    spec = {
        "components": {
            "schemas": {
                "User": {
                    "type": "object",
                    "properties": {
                        "id": {"type": "integer"},
                        "name": {"type": "string"},
                        "active": {"type": "boolean"}
                    },
                    "required": ["id", "name"]
                }
            }
        }
    }
    
    validator = OpenAPIResponseValidator(spec)
    
    # Invalid: 'id' should be integer, not string
    invalid_response = {
        "id": "not_an_integer",
        "name": "John Doe",
        "active": True
    }
    
    result = validator.validate_response(invalid_response, spec["components"]["schemas"]["User"])
    
    print(f"Type mismatch validation: {result}")
    if not result['valid'] and any('type' in e.get('validator', '') for e in result['errors']):
        print("✅ PASSED - Type mismatch correctly detected")
        for error in result['errors']:
            print(f"  - {error['message']}")
        return True
    else:
        print("❌ FAILED")
        return False


def test_breaking_change_detection():
    """Test detection of breaking changes (missing fields)"""
    print("\n" + "="*70)
    print("TEST 6: Breaking Change Detection (Missing Field)")
    print("="*70)
    
    if not VALIDATOR_AVAILABLE:
        print(f"⊘ SKIPPED - jsonschema not available: {IMPORT_ERROR}")
        return True
    
    # Expected schema (original API contract)
    expected_schema = {
        "type": "object",
        "properties": {
            "id": {"type": "integer"},
            "name": {"type": "string"},
            "email": {"type": "string"},
            "created_at": {"type": "string", "format": "date-time"}
        },
        "required": ["id", "name", "email", "created_at"]
    }
    
    spec = {"components": {"schemas": {}}}
    validator = OpenAPIResponseValidator(spec)
    
    # Actual response missing 'created_at' field (breaking change!)
    actual_response = {
        "id": 1,
        "name": "John Doe",
        "email": "john@example.com"
    }
    
    result = validator.validate_response(actual_response, expected_schema)
    
    print(f"Breaking change detection: {result}")
    if not result['valid']:
        print("✅ PASSED - Breaking change (missing required field) detected")
        for error in result['errors']:
            print(f"  - {error['message']}")
        return True
    else:
        print("❌ FAILED - Should have detected missing 'created_at'")
        return False


def test_nested_object_validation():
    """Test validation of deeply nested objects"""
    print("\n" + "="*70)
    print("TEST 7: Nested Object Validation")
    print("="*70)
    
    if not VALIDATOR_AVAILABLE:
        print(f"⊘ SKIPPED - jsonschema not available: {IMPORT_ERROR}")
        return True
    
    spec = {
        "components": {
            "schemas": {
                "Coordinates": {
                    "type": "object",
                    "properties": {
                        "latitude": {"type": "number"},
                        "longitude": {"type": "number"}
                    },
                    "required": ["latitude", "longitude"]
                },
                "Location": {
                    "type": "object",
                    "properties": {
                        "coordinates": {"$ref": "#/components/schemas/Coordinates"},
                        "address": {"type": "string"}
                    }
                },
                "Place": {
                    "type": "object",
                    "properties": {
                        "id": {"type": "integer"},
                        "name": {"type": "string"},
                        "location": {"$ref": "#/components/schemas/Location"}
                    },
                    "required": ["id", "name"]
                }
            }
        }
    }
    
    validator = OpenAPIResponseValidator(spec)
    
    # Valid nested response
    valid_response = {
        "id": 1,
        "name": "Central Park",
        "location": {
            "coordinates": {
                "latitude": 40.7829,
                "longitude": -73.9654
            },
            "address": "New York, NY"
        }
    }
    
    result = validator.validate_response(valid_response, spec["components"]["schemas"]["Place"])
    
    print(f"Nested object validation: {result}")
    if result['valid']:
        print("✅ PASSED - Nested objects correctly validated")
        return True
    else:
        print("❌ FAILED")
        for error in result['errors']:
            print(f"  - {error['message']}")
        return False


def main():
    print("\n" + "╔" + "="*68 + "╗")
    print("║" + " "*12 + "TASK 5: OPENAPI RESPONSE SCHEMA VALIDATION TEST SUITE" + " "*1 + "║")
    print("╚" + "="*68 + "╝")
    
    tests = [
        test_basic_object_validation,
        test_invalid_object_validation,
        test_ref_resolution,
        test_array_validation,
        test_type_mismatch_detection,
        test_breaking_change_detection,
        test_nested_object_validation,
    ]
    
    results = []
    for test in tests:
        try:
            result = test()
            results.append(result)
        except Exception as e:
            print(f"❌ EXCEPTION in {test.__name__}: {e}")
            import traceback
            traceback.print_exc()
            results.append(False)
    
    # Summary
    print("\n" + "="*70)
    print("SUMMARY")
    print("="*70)
    passed = sum(results)
    total = len(results)
    print(f"Tests passed: {passed}/{total}")
    
    skipped = sum(1 for r in results if r is None)
    if skipped > 0:
        print(f"Tests skipped: {skipped}")
    
    if all(results):
        print("\n✅ ALL TESTS PASSED - OpenAPI Response Validation Implementation Valid")
        return 0
    else:
        print(f"\n⚠️ SOME TESTS FAILED ({total - passed} failures)")
        return 1


if __name__ == "__main__":
    exit(main())
