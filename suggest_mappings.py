import json
import os
import re

def clean_suggest_exercise(raw_name):
    name = raw_name.strip().lower()
    if not name:
        return "Ignore"
        
    if name[0].isdigit() or name[0] in ['-', '–', '.', '/']:
        return "Ignore"
    
    # 1. Ignored comment patterns or status logs
    ignore_patterns = [
        r'^\d+(\.\d+)?\s*(kms|cal|cals|calories|min|mins|hb|kg)',
        r'^\d+\s*felt\s*heavy',
        r'^\d+\s*-\s*\d+\s*can\s*go\s*up',
        r'^\d+\s*-\s*\d+\s*too\s*heavy',
        r'^\d+\s*-\s*\d+\s*up\s*next',
        r'^\d+\s*-\s*\d+\s*wow',
        r'^\d+\s*-\s*\d+\s*check',
        r'^\d+\s*-\s*\d+\s*\+\s*\d+',
        r'^\d+\s*-\s*\d+\s*pr',
        r'^hb\s*avg',
        r'^cal\s*\d+',
        r'^incline\s*\d+(\.\d+)?',
        r'^cardio',
        r'^same',
        r'^af$',
        r'^good$',
        r'^wow$',
        r'^wide$',
        r'^different\s*exercise',
        r'^narrow\s*grip',
        r'^seat\s*position',
        r'^keep\s*opp\s*hand',
        r'^left\s*are\s*not\s*engaging',
        r'^lower\s*back\s*as\s*well',
        r'^elbows\s*upward',
        r'^don\'t\s*move\s*shoulder',
        r'^seat\s*back',
        r'^sweating\s*ass',
        r'^some\s*shit\s*where\s*we\s*walk',
        r'^bend\s*the\s*bench',
        r'^don\'t\s*arch',
        r'^a\s*bit\s*focus\s*on\s*shoulder',
        r'^arms$',
        r'^pull$',
        r'^push$',
        r'^legs$',
        r'^abs$',
        r'^custom$',
        r'^chest\s*shpulder',
        r'^use\s*horizontal\s*bar',
        r'^wide\s*grip'
    ]
    
    for pat in ignore_patterns:
        if re.search(pat, name):
            return "Ignore"
            
    # 2. Specific custom overrides
    if name == 'barbell':
        return "Preacher Curl (Barbell)"
    if name == 'dumble':
        return "Bicep Curl (Dumbbell)"
    if name == 'hor':
        return "Seated Cable Row"
    if name == 'tricep':
        return "Tricep Pushdown (Cable)"
        
    # 3. Chest & Press
    if 'bench press' in name or 'bench' in name or 'bp' in name:
        if 'incline' in name:
            return "Incline Dumbbell Bench Press"
        else:
            return "Dumbbell Bench Press"
            
    if 'pushup' in name or 'puhsup' in name:
        return "Push Up"
        
    if 'hori push' in name or 'chest press' in name or 'chest push' in name or 'hori chest press' in name or 'chest press' in name or 'incline press' in name:
        return "Chest Press (Machine)"
        
    if 'fly' in name or 'flies' in name:
        if 'back' in name or 'reverse' in name or 'shoulder' in name or 'horizontal' in name or 'hori' in name:
            return "Reverse Fly (Dumbbell)"
        else:
            return "Chest Fly (Dumbbell)"
        
    # 4. Shoulders & Raises
    if 'machine shoulder press' in name or 'shoulder press machine' in name or 'machine shoulder' in name:
        return "Shoulder Press (Machine)"
        
    if 'shoulder press' in name or 'shpulder press' in name or 'shoulder push' in name:
        return "Dumbbell Shoulder Press"
        
    if 'lateral raise' in name or 'lateral' in name or 'cable raise' in name:
        if 'hammer' not in name and 'iso' not in name:
            return "Lateral Raise (Cable)"
            
    # 5. Back & Pulls
    if 'pull up' in name or 'pullups' in name or 'pull-ups' in name:
        return "Pull Up"
        
    if 'hammer pull' in name or 'iso lateral' in name:
        return "Machine Row"
        
    if 'hori' in name or 'horizontal' in name or 'izontal' in name or 'bentover pull' in name:
        if 'pull' in name or 'close grip' in name or 'row' in name or 'grip' in name or 'close' in name:
            return "Seated Cable Row"
            
    if 'vertical pull' in name or 'lat pull' in name or 'latpull' in name or 'close grip pull' in name or 'close vertical' in name or 'vp' in name:
        return "Lat Pulldown (Cable)"
        
    if 'hori pull' in name or 'horizontal pull' in name or 'horizontal close' in name or 'row' in name or 'close horizontal' in name or 'close grip' in name or 'horizontal fly' in name or 'flies' in name:
        if 'fly' in name or 'flies' in name:
            return "Reverse Fly (Dumbbell)"
        return "Seated Cable Row"
        
    if 'back fly' in name or 'backfly' in name or 'reverse fly' in name or 'back shoulder fly' in name or 'backbfly' in name:
        return "Reverse Fly (Dumbbell)"
        
    if 'back extension' in name:
        return "Back Extension"
        
    # 6. Legs
    if 'leg press' in name or 'legpress' in name:
        return "Leg Press"
        
    if 'leg ext' in name or 'leg extension' in name or 'quad machine' in name:
        return "Leg Extension (Machine)"
        
    if 'ham curls' in name or 'leg curl' in name or 'hamcurl' in name or 'seated ham' in name or 'hams' in name or 'hamstring' in name:
        return "Seated Leg Curl (Machine)"
        
    if 'bulgarian' in name:
        return "Bulgarian Split Squat"
        
    if 'lunge' in name:
        return "Lunge (Dumbbell)"
        
    if 'front leg raise' in name:
        return "Lying Leg Raise"
        
    # 7. Biceps & Triceps
    if 'hammer' in name and 'curl' in name:
        if 'cable' in name or 'rope' in name:
            return "Hammer Curl (Cable)"
        return "Hammer Curl (Dumbbell)"
        
    if 'preacher' in name or 'preachee' in name or 'preqcher' in name:
        if 'barbell' in name:
            return "Preacher Curl (Barbell)"
        elif 'machine' in name:
            return "Preacher Curl (Machine)"
        elif 'hammer' in name:
            return "Hammer Curl (Dumbbell)"
        else:
            return "Dynamic: Preacher Curl"
            
    if 'barbell curl' in name:
        return "Bicep Curl (Barbell)"
        
    if 'bicep curl' in name or 'bicep' in name or 'b curls' in name or 'machine curl' in name or 'cable curl' in name or 'seated curls' in name or 'bentover curl' in name:
        return "Bicep Curl (Cable)"
        
    if 'reverse curl' in name or 'reverse bicep curl' in name:
        return "Reverse Curl (Barbell)"
        
    if 'forearm' in name:
        return "Wrist Curl (Barbell)"
        
    # Triceps Extension / Overhead Extension (Cable)
    if 'overhead' in name or 'overhead ext' in name or 'overhead extension' in name or 'pullover' in name:
        return "Overhead Tricep Extension (Cable)"
        
    # Cable pushdown / extension
    if 'pushdown' in name or 'pulldown' in name or 'rope pushdown' in name or 'tricep downfown' in name or 'tricep ext' in name or 'tricep extension' in name or 'triceps ext' in name or 'ticep ext' in name or 'trciep ext' in name or 'trciep pushdown' in name or 'trciep pulldown' in name or 'tricwp pushdown' in name or 'single pushdown' in name or 'single hand tricep' in name or 'pull belowand twist' in name or 'tricpe rope ext' in name or 'bentover tricep' in name or 'tricep single arm' in name:
        return "Tricep Pushdown (Cable)"
        
    # 8. Core
    if 'plank' in name:
        return "Plank"
    if 'ab wheel' in name:
        return "Ab Wheel Rollout"
    if 'crunch' in name or 'abs curl' in name or 'floor swiper' in name:
        return "Crunch"
        
    # 9. Calf Raise
    if 'calf' in name or 'calves' in name:
        return "Calf Raise (Seated)"
        
    return raw_name # default fallback to itself for manual review

def main():
    mapping_path = "exercise_mapping.json"
    if not os.path.exists(mapping_path):
        print(f"Error: {mapping_path} not found.")
        return
        
    with open(mapping_path, 'r', encoding='utf-8') as f:
        mapping = json.load(f)
        
    suggested = {}
    for k in mapping.keys():
        suggested[k] = clean_suggest_exercise(k)
        
    with open(mapping_path, 'w', encoding='utf-8') as f:
        json.dump(suggested, f, indent=2, ensure_ascii=False)
        
    print(f"Successfully updated {mapping_path} with standard exercise suggestions.")

if __name__ == '__main__':
    main()
