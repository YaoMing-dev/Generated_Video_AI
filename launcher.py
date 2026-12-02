"""Điểm khởi động cho bản .exe: bấm đúp là chạy server và mở trình duyệt."""
import sys
import traceback


def main() -> None:
    frozen = bool(getattr(sys, "frozen", False))
    try:
        import gfa  # noqa: F401  (ép UTF-8 cho console)
        from gfa.web import serve

        if frozen:
            try:
                import ctypes
                ctypes.windll.kernel32.SetConsoleTitleW("Gemini Flow Studio - đóng cửa sổ này để tắt app")
            except Exception:
                pass
        print("=" * 60)
        print(" Gemini Flow Studio")
        print(" Giữ cửa sổ này mở trong lúc dùng app. Đóng cửa sổ = tắt app.")
        print("=" * 60)
        serve()
    except SystemExit as e:
        if e.code not in (None, 0):
            print(f"\n{e.code}")
            if frozen:
                input("\nNhấn Enter để đóng...")
    except KeyboardInterrupt:
        pass
    except Exception:
        traceback.print_exc()
        if frozen:
            input("\nApp gặp lỗi. Chụp màn hình cửa sổ này gửi người phát triển, rồi nhấn Enter để đóng...")


if __name__ == "__main__":
    main()
