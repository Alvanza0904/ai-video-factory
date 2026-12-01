from editorial_brain import build_script, classify_intent

def main():
    topic = "Kenapa JAECOO J5 jadi penjualan nomor 1?"
    assert classify_intent(topic) == "sales_analysis"
    scenes = build_script(topic, "JAECOO", 60)
    assert scenes and len(scenes) == 8
    script = " ".join(x["narration"].lower() for x in scenes)
    for phrase in ("pembeli", "value", "dibandingkan", "periode", "data"):
        assert phrase in script, f"Missing editorial reasoning: {phrase}"
    assert "nomor satu" not in script or "belum" in script
    comparison = build_script("JAECOO J5 vs SUV listrik lain", "JAECOO", 45)
    assert comparison and len(comparison) == 7
    assert "harga" in " ".join(x["narration"].lower() for x in comparison)
    review = build_script("Review jujur kelebihan dan kekurangan J5", "JAECOO", 30)
    assert review and len(review) == 5
    print("Editorial brain tests passed.")

if __name__ == "__main__":
    main()
