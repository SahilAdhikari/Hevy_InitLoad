import docx
import re
import json
import os

def load_workout_mappings(mapping_path):
    if not os.path.exists(mapping_path):
        return {}
    mapping = {}
    with open(mapping_path, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            parts = line.split(' - ', 1)
            if len(parts) != 2:
                parts = line.split('-', 1)
            if len(parts) != 2:
                continue
            orig = parts[0].strip()
            rest = parts[1].strip()
            insert_in_raw = False
            if '|' in rest:
                new_cat, action = rest.split('|', 1)
                new_cat = new_cat.strip()
                insert_in_raw = True
            else:
                new_cat = rest
            mapping[orig.lower()] = {
                "original": orig,
                "new_category": new_cat,
                "insert_in_raw": insert_in_raw
            }
    return mapping

def should_exclude_raw_line(line, mappings):
    lower_line = line.strip().lower()
    # 1. Check for mins/cal stuff
    if re.search(r'\b(min|mins|cal|cals|calories)\b', lower_line):
        return True
        
    # 2. Check for workout type/category names
    categories = {"push", "pull", "legs", "arms", "custom", "ignore"}
    if lower_line in categories:
        return True
        
    # Check for specific compound header patterns that appear in raw_lines
    if any(lower_line.startswith(pfx) for pfx in ["legs (", "legs +", "pull +", "pull workout"]):
        return True
        
    # These are original workout type strings from distinct_workouts.txt that represent exercises
    exercise_workout_types = {
        "bench press", "bentover vertical pull", "incline bench", 
        "leg press", "puhsups", "pull ups", "pullups", "push-ups", "pushups", "squats"
    }
    
    if mappings and lower_line in mappings:
        # If it matches a mapping but is not one of the exercise workout types, it's a category/header
        if lower_line not in exercise_workout_types:
            return True
            
    return False

def get_split_date_info(line):
    line_clean = line.strip().lower()
    if '30/03' in line_clean:
        return ('2026-03-30', 'Legs')
    elif '31/03' in line_clean:
        return ('2026-03-31', 'Pull')
    elif '1/04' in line_clean or '01/04' in line_clean:
        return ('2026-04-01', 'Arms')
    elif '2/04' in line_clean or '02/04' in line_clean:
        return ('2026-04-02', 'Pull')
    elif '3/04' in line_clean or '03/04' in line_clean:
        return ('2026-04-03', 'Custom')
    elif '6/04' in line_clean or '06/04' in line_clean:
        return ('2026-04-06', 'Pull')
    elif '7/04' in line_clean or '07/04' in line_clean:
        return ('2026-04-07', 'Legs')
    elif '8/04' in line_clean or '08/04' in line_clean:
        return ('2026-04-08', 'Push')
    elif '9/04' in line_clean or '09/04' in line_clean:
        return ('2026-04-09', 'Arms')
    return None

def apply_splits_internal(sessions):
    new_sessions = []
    for x in sessions:
        # A. Split 2025-02-05 (Pull) into 2025-02-05 (Pull) and 2025-02-07 (Legs)
        if x['date'] == '2025-02-05':
            raw = x['raw_lines']
            idx = next((i for i, l in enumerate(raw) if l.strip().lower() in ['legs', 'leg press'] or l.strip() == '40 - 15'), -1)
            if idx != -1:
                leg_raw = raw[idx:]
                if leg_raw[0].strip() == '40 - 15':
                    leg_raw.insert(0, 'Leg Press')
                elif leg_raw[0].strip().lower() == 'legs':
                    leg_raw[0] = 'Leg Press'
                new_sessions.append({'date': '2025-02-05', 'workout_type': 'Pull', 'raw_lines': raw[:idx], 'comment': ''})
                new_sessions.append({'date': '2025-02-07', 'workout_type': 'Legs', 'raw_lines': leg_raw, 'comment': ''})
            else:
                new_sessions.append(x)
                
        # B. Split 2025-02-13 (Legs) and update Custom workout
        elif x['date'] == '2025-02-13':
            if x['workout_type'] == 'Legs':
                raw = x['raw_lines']
                idx = next((i for i, l in enumerate(raw) if l.strip().lower() == 'pushups'), -1)
                if idx != -1:
                    new_sessions.append({'date': '2025-02-13', 'workout_type': 'Legs', 'raw_lines': raw[:idx], 'comment': ''})
                    new_sessions.append({'date': '2025-02-14', 'workout_type': 'Push', 'raw_lines': raw[idx:], 'comment': ''})
                else:
                    new_sessions.append(x)
            elif x['workout_type'] == 'Custom':
                x['date'] = '2025-02-14'
                new_sessions.append(x)
            else:
                new_sessions.append(x)
                
        # C. Split 2025-04-21 (Push) into 2025-04-21 (Push) and 2025-04-22 (Legs)
        elif x['date'] == '2025-04-21' and x['workout_type'] == 'Push':
            raw = x['raw_lines']
            idx = next((i for i, l in enumerate(raw) if l.strip() == '22-04' or 'single leg press' in l.lower()), -1)
            if idx != -1:
                split_start = idx + 1 if raw[idx].strip() == '22-04' else idx
                new_sessions.append({'date': '2025-04-21', 'workout_type': 'Push', 'raw_lines': raw[:idx], 'comment': ''})
                new_sessions.append({'date': '2025-04-22', 'workout_type': 'Legs', 'raw_lines': raw[split_start:], 'comment': ''})
            else:
                new_sessions.append(x)
                
        # D. Split 2026-03-10 (Legs) into 2026-03-10 (Legs) and 2026-03-11 (Arms)
        elif x['date'] == '2026-03-10' and x['workout_type'] == 'Legs':
            raw = x['raw_lines']
            idx = next((i for i, l in enumerate(raw) if l.strip().lower() == 'tricep ext'), -1)
            if idx != -1:
                new_sessions.append({'date': '2026-03-10', 'workout_type': 'Legs', 'raw_lines': raw[:idx], 'comment': ''})
                new_sessions.append({'date': '2026-03-11', 'workout_type': 'Arms', 'raw_lines': raw[idx:], 'comment': ''})
            else:
                new_sessions.append(x)
                
        # E. Split 2026-06-11 (Push) into 2026-06-11 (Push) and 2026-06-12 (Pull)
        elif x['date'] == '2026-06-11' and x['workout_type'] == 'Push':
            raw = x['raw_lines']
            idx = next((i for i, l in enumerate(raw) if '12/06' in l or 'latpull' in l.lower()), -1)
            if idx != -1:
                push_raw = raw[:idx]
                while push_raw and push_raw[-1].strip() in ['Cardio', 'Back and moni bicep']:
                    push_raw.pop()
                pull_raw = raw[idx:]
                start_ex = next((k for k, l in enumerate(pull_raw) if 'latpull' in l.lower()), 0)
                new_sessions.append({'date': '2026-06-11', 'workout_type': 'Push', 'raw_lines': push_raw, 'comment': ''})
                new_sessions.append({'date': '2026-06-12', 'workout_type': 'Pull', 'raw_lines': pull_raw[start_ex:], 'comment': ''})
            else:
                new_sessions.append(x)
                
        # F. Split 2026-03-26 Push into 10 separate workouts by date markers
        elif x['date'] == '2026-03-26' and x['workout_type'] == 'Push':
            curr_date = '2026-03-26'
            curr_type = 'Push'
            curr_raw = []
            
            for line in x['raw_lines']:
                info = get_split_date_info(line)
                if info:
                    new_sessions.append({'date': curr_date, 'workout_type': curr_type, 'raw_lines': curr_raw, 'comment': ''})
                    curr_date, curr_type = info
                    curr_raw = []
                else:
                    curr_raw.append(line)
            new_sessions.append({'date': curr_date, 'workout_type': curr_type, 'raw_lines': curr_raw, 'comment': ''})
            
        # G. Split 2026-04-20 Pull into multiple sessions by date markers
        elif x['date'] == '2026-04-20' and x['workout_type'] == 'Pull':
            curr_date = '2026-04-20'
            curr_type = 'Pull'
            curr_raw = []
            split_dates_april = {
                '21/04': ('2026-04-21', 'Legs'),
                '23/04': ('2026-04-23', 'Push'),
                '24/04': ('2026-04-24', 'Arms'),
                '27/04': ('2026-04-27', 'Pull'),
                '28/04': ('2026-04-28', 'Legs')
            }
            for line in x['raw_lines']:
                cleaned = line.strip()
                match_key = None
                for k in split_dates_april:
                    if k in cleaned:
                        match_key = k
                        break
                if match_key:
                    new_sessions.append({'date': curr_date, 'workout_type': curr_type, 'raw_lines': curr_raw, 'comment': ''})
                    curr_date, curr_type = split_dates_april[match_key]
                    curr_raw = []
                else:
                    curr_raw.append(line)
            # Prepend 'Leg Press' for the April 28 Legs workout if it's missing
            if curr_date == '2026-04-28' and curr_raw and curr_raw[0] != 'Leg Press':
                curr_raw.insert(0, 'Leg Press')
            new_sessions.append({'date': curr_date, 'workout_type': curr_type, 'raw_lines': curr_raw, 'comment': ''})

        # H. Split 2026-04-29 (Push) at '30/04'
        elif x['date'] == '2026-04-29' and x['workout_type'] == 'Push':
            raw = x['raw_lines']
            idx = next((i for i, l in enumerate(raw) if '30/04' in l), -1)
            if idx != -1:
                arms_raw = raw[idx+1:]
                if arms_raw and arms_raw[0] != 'Tricep Pushdown':
                    arms_raw.insert(0, 'Tricep Pushdown')
                new_sessions.append({'date': '2026-04-29', 'workout_type': 'Push', 'raw_lines': raw[:idx], 'comment': ''})
                new_sessions.append({'date': '2026-04-30', 'workout_type': 'Arms', 'raw_lines': arms_raw, 'comment': ''})
            else:
                new_sessions.append(x)

        # I. Split 2026-05-18 (Pull) at '19/05'
        elif x['date'] == '2026-05-18' and x['workout_type'] == 'Pull':
            raw = x['raw_lines']
            idx = next((i for i, l in enumerate(raw) if '19/05' in l), -1)
            if idx != -1:
                new_sessions.append({'date': '2026-05-18', 'workout_type': 'Pull', 'raw_lines': raw[:idx], 'comment': ''})
                new_sessions.append({'date': '2026-05-19', 'workout_type': 'Legs', 'raw_lines': raw[idx+1:], 'comment': ''})
            else:
                new_sessions.append(x)

        # J. Split 2026-06-04 (Push) at '10/06'
        elif x['date'] == '2026-06-04' and x['workout_type'] == 'Push':
            raw = x['raw_lines']
            idx = next((i for i, l in enumerate(raw) if '10/06' in l), -1)
            if idx != -1:
                new_sessions.append({'date': '2026-06-04', 'workout_type': 'Push', 'raw_lines': raw[:idx], 'comment': ''})
                new_sessions.append({'date': '2026-06-10', 'workout_type': 'Arms', 'raw_lines': raw[idx+1:], 'comment': ''})
            else:
                new_sessions.append(x)
                
        else:
            new_sessions.append(x)

    new_sessions.sort(key=lambda s: s['date'])
    return new_sessions

def parse_phase_1(docx_path, output_json_path):
    doc = docx.Document(docx_path)
    
    # Load mappings first
    mapping_path = "distinct_workouts.txt"
    mappings = load_workout_mappings(mapping_path)
    
    # Load existing comments if the file exists to preserve user edits
    existing_comments = {}
    if os.path.exists(output_json_path):
        try:
            with open(output_json_path, 'r', encoding='utf-8') as f:
                old_sessions = json.load(f)
                for s in old_sessions:
                    if s.get("comment"):
                        raw_key = "".join(s["raw_lines"][:2]).strip().lower()
                        existing_comments[(s["date"], raw_key)] = s["comment"]
        except Exception:
            pass
    
    sessions = []
    current_session = None
    current_year = 2024
    last_month = 5
    
    # regex for date: matches 9/05, 10/05, 16/05/23, 16/05/2023
    date_pattern = re.compile(r"^\s*(\d{1,2})\s*/\s*(\d{1,2})(?:\s*/\s*(\d{2,4}))?\s*$")
    
    for para in doc.paragraphs:
        text = para.text.strip()
        if not text:
            continue
            
        # Clean up known typos/garbage in the raw text
        text = text.replace("– ,,x x,", "").strip()
            
        date_match = date_pattern.match(text)
        if date_match:
            day = int(date_match.group(1))
            month = int(date_match.group(2))
            
            if month <= 3 and last_month >= 9:
                current_year += 1
                
            last_month = month
            
            date_str = f"{current_year}-{month:02d}-{day:02d}"
            
            if current_session:
                sessions.append(current_session)
                
            current_session = {
                "date": date_str,
                "workout_type": None,
                "raw_lines": []
            }
        else:
            if current_session:
                # Check if this line is an ignore line (starts with 'weight' or is mapped to 'Ignore')
                is_ignore = text.lower().startswith("weight")
                if not is_ignore:
                    wt_lower = text.lower()
                    if wt_lower in mappings and mappings[wt_lower]["new_category"].lower() == "ignore":
                        is_ignore = True
                        
                if is_ignore:
                    continue
                    
                if current_session["workout_type"] is None:
                    # The first non-ignored line after the date is assumed to be the workout type (e.g. Push, Pull)
                    current_session["workout_type"] = text
                else:
                    current_session["raw_lines"].append(text)
                    
    if current_session:
        sessions.append(current_session)
        
    # Discard all workouts before 2025-01-28
    sessions = [s for s in sessions if s["date"] >= "2025-01-28"]
        
    # Apply workout type mappings and clean raw_lines
    for session in sessions:
        wt = session.get("workout_type")
        if wt and mappings:
            wt_lower = wt.strip().lower()
            if wt_lower in mappings:
                rule = mappings[wt_lower]
                if rule["insert_in_raw"]:
                    session["raw_lines"].insert(0, wt)
                session["workout_type"] = rule["new_category"]
        
        # Clean raw_lines by removing mins, cardio, and workout type/category headers
        cleaned_raw = []
        for line in session["raw_lines"]:
            if not should_exclude_raw_line(line, mappings):
                cleaned_raw.append(line)
        session["raw_lines"] = cleaned_raw
        
    # Apply all programmatic splits
    sessions = apply_splits_internal(sessions)
    
    # Filter out empty sessions
    sessions = [s for s in sessions if len(s["raw_lines"]) > 0]
    
    # Restore comments based on split session keys
    for session in sessions:
        raw_key = "".join(session["raw_lines"][:2]).strip().lower()
        session["comment"] = existing_comments.get((session["date"], raw_key), "")
        
    with open(output_json_path, 'w', encoding='utf-8') as f:
        json.dump(sessions, f, indent=2, ensure_ascii=False)
        
    print(f"Phase 1 complete: Extracted {len(sessions)} sessions to {output_json_path}")
def extract_exercises(json_path, mapping_path):
    with open(json_path, 'r', encoding='utf-8') as f:
        sessions = json.load(f)
        
    unique_text = set()
    for s in sessions:
        if s["workout_type"]:
            # If workout type is something like 'Pushups', it's an exercise
            unique_text.add(s["workout_type"].strip())
            
        for line in s["raw_lines"]:
            line = line.strip()
            if not line: continue
            
            # If line is just numbers, dashes, slashes, pluses, spaces, it's a rep log
            if re.match(r'^[\d\s\-\+\/\.]+$', line):
                continue
                
            # If it's a cardio/time note
            if re.search(r'\b(mins|cal)\b', line.lower()):
                continue
                
            unique_text.add(line)
            
    # Load existing mapping if it exists to preserve user edits
    mapping = {}
    if os.path.exists(mapping_path):
        with open(mapping_path, 'r', encoding='utf-8') as f:
            mapping = json.load(f)
            
    # Purge keys that are no longer present in the parsed workout logs
    original_len = len(mapping)
    mapping = {k: v for k, v in mapping.items() if k in unique_text}
    purged = original_len - len(mapping)
            
    # Add any new keys that were found
    added = 0
    for k in sorted(unique_text):
        if k not in mapping:
            mapping[k] = k
            added += 1
            
    # Sort the mapping by key for readability
    mapping = {k: mapping[k] for k in sorted(mapping.keys())}
    
    with open(mapping_path, 'w', encoding='utf-8') as f:
        json.dump(mapping, f, indent=2, ensure_ascii=False)
        
    print(f"Phase 2 complete: Mapping has {len(mapping)} entries ({added} new, {purged} purged obsolete) in {mapping_path}")

import csv

def parse_log_line(line):
    line_clean = re.sub(r'[a-zA-Z\s!\?😁\(\)\*]+$', '', line).strip()
    
    # Check if it matches Weight - Reps format
    match = re.match(r'^([\d\.]+)\s*-\s*(.+)$', line_clean)
    if match:
        weight_str = match.group(1)
        reps_str = match.group(2)
        try:
            weight = float(weight_str)
        except ValueError:
            return None
            
        # If there is a +, only take the part before it
        if '+' in reps_str:
            reps_str = reps_str.split('+')[0].strip()
            
        # Check if there is a slash / for unilateral
        if '/' in reps_str:
            parts = [p.strip() for p in reps_str.split('/')]
            try:
                rep_vals = [int(p) for p in parts if p.isdigit()]
                if len(rep_vals) >= 2:
                    min_rep = min(rep_vals)
                    return [(weight, min_rep), (weight, min_rep)] # two sets
                elif len(rep_vals) == 1:
                    return [(weight, rep_vals[0])]
            except ValueError:
                pass
        
        # Standard single set
        try:
            reps_str_digits = re.search(r'^\d+', reps_str)
            if reps_str_digits:
                reps = int(reps_str_digits.group())
                return [(weight, reps)]
        except ValueError:
            pass
            
    # Check if it's just a single number (reps only, e.g. bodyweight)
    match_single = re.match(r'^(\d+)$', line_clean)
    if match_single:
        reps = int(match_single.group(1))
        return [(0.0, reps)]
        
    return None

HEVY_TO_STRONG = {
    "Push Up": "Push-Up",
    "Incline Dumbbell Bench Press": "Incline Bench Press (Dumbbell)",
    "Dumbbell Bench Press": "Bench Press (Dumbbell)",
    "Dumbbell Shoulder Press": "Shoulder Press (Dumbbell)",
    "Chest Fly (Dumbbell)": "Dumbbell Fly",
    "Reverse Fly (Dumbbell)": "Rear Delt Fly (Dumbbell)",
    "Tricep Pushdown (Cable)": "Triceps Pushdown (Cable)",
    "Overhead Tricep Extension (Cable)": "Triceps Extension (Cable)",
    "Pull Up": "Pull-Up",
    "Calf Raise (Seated)": "Seated Calf Raise (Machine)",
    "Ab Wheel Rollout": "Ab Wheel",
    "Machine Row": "Row (Machine)"
}

def generate_csv_versions(json_path, mapping_path, base_path_no_ext):
    if not os.path.exists(json_path) or not os.path.exists(mapping_path):
        print("Error: JSON or exercise mapping path does not exist.")
        return
        
    with open(json_path, 'r', encoding='utf-8') as f:
        sessions = json.load(f)
        
    with open(mapping_path, 'r', encoding='utf-8') as f:
        mapping = json.load(f)
        
    paths = {
        "comma": f"{base_path_no_ext}_comma.csv",
        "semicolon": f"{base_path_no_ext}_semicolon.csv",
        "semicolon_euro": f"{base_path_no_ext}_semicolon_euro.csv"
    }
    
    files = {}
    writers = {}
    
    for key, path in paths.items():
        f = open(path, 'w', encoding='utf-8', newline='')
        files[key] = f
        delim = ',' if key == 'comma' else ';'
        writers[key] = csv.writer(f, delimiter=delim)
        writers[key].writerow([
            "Date", "Workout Name", "Exercise Name", "Set Order", 
            "Weight", "Weight Unit", "Reps", "RPE", "Distance", 
            "Distance Unit", "Seconds", "Notes", "Workout Notes", "Workout Duration"
        ])
        
    total_sets = 0
    for s in sessions:
        date_str = f"{s['date']} 12:00:00"
        workout_name = f"{s['workout_type']} Workout"
        workout_notes = s.get("comment", "")
        
        # Group raw lines into exercise blocks
        exercise_blocks = []
        curr_raw_ex = None
        curr_logs = []
        
        for line in s["raw_lines"]:
            line_clean = line.strip()
            if not line_clean:
                continue
                
            mapped_val = mapping.get(line_clean)
            if mapped_val and mapped_val != "Ignore":
                if curr_raw_ex is not None and curr_logs:
                    exercise_blocks.append((curr_raw_ex, curr_logs))
                curr_raw_ex = line_clean
                curr_logs = []
            else:
                if mapped_val == "Ignore":
                    continue
                sets = parse_log_line(line_clean)
                if sets:
                    curr_logs.append(line_clean)
                    
        if curr_raw_ex is not None and curr_logs:
            exercise_blocks.append((curr_raw_ex, curr_logs))
            
        # Process each block
        for raw_ex, log_lines in exercise_blocks:
            parsed_sets = []
            for log in log_lines:
                sets = parse_log_line(log)
                if sets:
                    parsed_sets.extend(sets)
                    
            if not parsed_sets:
                continue
                
            standard_name = mapping[raw_ex]
            if standard_name == "Dynamic: Preacher Curl":
                has_light = any(w < 10.0 for w, r in parsed_sets)
                if has_light:
                    standard_name = "Preacher Curl (Dumbbell)"
                else:
                    standard_name = "Preacher Curl (Barbell)"
                    
            # Map Hevy standard name to Strong standard name
            strong_name = HEVY_TO_STRONG.get(standard_name, standard_name)
            
            for idx, (weight, reps) in enumerate(parsed_sets):
                set_order = idx + 1
                
                # Format weight for standard (dot) decimal
                weight_str_dot = f"{int(weight)}" if weight.is_integer() else f"{weight}"
                
                # Format weight for euro (comma) decimal
                weight_str_comma = weight_str_dot.replace('.', ',')
                
                # Write to comma file
                writers["comma"].writerow([
                    date_str,
                    workout_name,
                    strong_name,
                    str(set_order),
                    weight_str_dot,
                    "kg",
                    str(reps),
                    "", # RPE
                    "", # Distance
                    "", # Distance Unit
                    "0", # Seconds (using default 0 to prevent validation error)
                    "", # Notes
                    workout_notes,
                    "1h 0m"  # Workout Duration (using default to prevent validation error)
                ])
                
                # Write to semicolon file
                writers["semicolon"].writerow([
                    date_str,
                    workout_name,
                    strong_name,
                    str(set_order),
                    weight_str_dot,
                    "kg",
                    str(reps),
                    "", # RPE
                    "", # Distance
                    "", # Distance Unit
                    "0", # Seconds
                    "", # Notes
                    workout_notes,
                    "1h 0m"  # Workout Duration
                ])
                
                # Write to semicolon_euro file
                writers["semicolon_euro"].writerow([
                    date_str,
                    workout_name,
                    strong_name,
                    str(set_order),
                    weight_str_comma,
                    "kg",
                    str(reps),
                    "", # RPE
                    "", # Distance
                    "", # Distance Unit
                    "0", # Seconds
                    "", # Notes
                    workout_notes,
                    "1h 0m"  # Workout Duration
                ])
                
                total_sets += 1
                
    for f in files.values():
        f.close()
        
    print(f"Generated three import versions of {base_path_no_ext} ({total_sets} sets per version):")
    print(f"  -> {paths['comma']}")
    print(f"  -> {paths['semicolon']}")
    print(f"  -> {paths['semicolon_euro']}")

if __name__ == "__main__":
    parse_phase_1("Workout.docx", "parsed_sections.json")
    extract_exercises("parsed_sections.json", "exercise_mapping.json")
    generate_csv_versions("parsed_sections.json", "exercise_mapping.json", "strong")
    generate_csv_versions("parsed_sections.json", "exercise_mapping.json", "hevy_import")
