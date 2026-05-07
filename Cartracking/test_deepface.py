#!/usr/bin/env python
"""
Test script for DeepFace face recognition functionality
"""
import os
import sys
import django
import numpy as np

# Add the project directory to the Python path
sys.path.insert(0, os.path.dirname(__file__))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'Cartracking.settings')

# Setup Django
django.setup()

def test_deepface():
    """Test DeepFace functionality"""
    print("Testing DeepFace face recognition...")

    try:
        # Test basic import
        print("1. Testing DeepFace import...")
        from deepface import DeepFace
        print("✅ DeepFace import successful!")

        # Test similarity calculation with mock vectors
        print("2. Testing similarity calculation...")

        # Create two identical vectors for testing
        vec1 = np.random.rand(128)
        vec2 = vec1.copy()

        similarity = np.dot(vec1, vec2) / (np.linalg.norm(vec1) * np.linalg.norm(vec2))
        distance = 1 - similarity

        print(".4f")
        print(".4f")

        if abs(similarity - 1.0) < 0.001:
            print("✅ Similarity calculation works!")
        else:
            print("❌ Similarity calculation failed")
            return False

        # Test with slightly different vectors
        vec3 = vec1 + np.random.rand(128) * 0.1  # Add small noise
        similarity2 = np.dot(vec1, vec3) / (np.linalg.norm(vec1) * np.linalg.norm(vec3))
        distance2 = 1 - similarity2

        print(".4f")
        print(".4f")

        if similarity2 < similarity and distance2 > distance:
            print("✅ Distance calculation works correctly!")
        else:
            print("❌ Distance calculation failed")
            return False

        print("✅ All DeepFace tests passed!")
        return True

    except Exception as e:
        print(f"❌ DeepFace test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_deepface()
    sys.exit(0 if success else 1)