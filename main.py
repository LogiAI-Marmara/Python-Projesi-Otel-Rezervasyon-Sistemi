"""Programı başlatır:  python main.py"""
import os

from arayuz.uygulama import Uygulama
from cekirdek.otel import Otel

VERI_KLASORU = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")


def main():
    Uygulama(Otel(VERI_KLASORU)).mainloop()


if __name__ == "__main__":
    main()
