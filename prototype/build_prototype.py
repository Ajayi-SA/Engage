"""
Assembles the final single-file Engage_Prototype.html from its three source parts:
  - app_template.html  (HTML structure + CSS design system, with __APP_DATA__ / __APP_JS__ placeholders)
  - app_data.json      (data payload exported by step9_export_app_data.py)
  - app_logic.js       (all application JavaScript)

Run this after regenerating app_data.json (step9) and/or editing app_logic.js / app_template.html.
"""
with open('app_template.html') as f:
    template = f.read()
with open('app_data.json') as f:
    data_json = f.read()
with open('app_logic.js') as f:
    js = f.read()

out = template.replace('__APP_DATA__', data_json).replace('__APP_JS__', js)

with open('Engage_Prototype.html', 'w') as f:
    f.write(out)

print(f'Wrote Engage_Prototype.html ({len(out)/1024:.1f} KB)')
