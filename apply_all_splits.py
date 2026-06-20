from pipeline import parse_phase_1, extract_exercises

def main():
    print("Running pipeline phase 1 and extracting exercises...")
    parse_phase_1("Workout.docx", "parsed_sections.json")
    extract_exercises("parsed_sections.json", "exercise_mapping.json")
    print("All splits and updates applied successfully.")

if __name__ == "__main__":
    main()
