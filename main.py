import sys
from PySide6.QtWidgets import QApplication

from pet import Pet

# Starts here!
def main():
    app = QApplication(sys.argv)
    if len(sys.argv) > 1:
        pet_name = sys.argv[1]
    else:
        pet_name = "Slime"

    # essential, unless it would not show up  
    pet = Pet(pet_name)
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
