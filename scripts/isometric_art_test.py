from PIL import Image, ImageDraw
from isometric_art import draw_isometric_stage

def main():
    cases = [
        ("car", "SUV DI JALAN"),
        ("threecars", "BANDINGKAN"),
        ("charging", "PENGISIAN"),
        ("battery", "BATERAI"),
        ("temperature", "SUHU"),
        ("motor", "PENGGERAK"),
        ("chart", "VALUE"),
        ("checklist", "CEK OPSI"),
    ]
    for visual, title in cases:
        image = Image.new("RGB", (540, 960), "#F3F0E4")
        draw = ImageDraw.Draw(image)
        draw_isometric_stage(draw, {"visual": visual, "title": title}, .42)
        assert image.getbbox() == (0, 0, 540, 960)
    print("Isometric scene tests passed.")

if __name__ == "__main__":
    main()
