from pathlib import Path

# --- Файловая система ---
# Предполагается, что этот файл находится в ultrasound_pipeline/src
PROJECT_ROOT = Path(__file__).parent.parent

DATA_DIR = PROJECT_ROOT / "data"
OUTPUT_DIR = PROJECT_ROOT / "output"
INTERMEDIATE_DIR = OUTPUT_DIR / "intermediate"
FINAL_DIR = OUTPUT_DIR / "final"

# --- Константы структуры данных ---

# 18 сегментов стенки левого желудочка
SEGMENTS = [
    "BAS", "BA", "BAL", "BIL", "BI", "BIS",
    "MAS", "MA", "MAL", "MIL", "MI", "MIS",
    "AAS", "AA", "AAL", "AIL", "AI", "AIS"
]

# Метрики, которые извлекаются для каждого сегмента из XLSX
SEGMENT_METRICS = [
    "strain_percent",
    "strain_sr_1_s",
    "strain_Time_to_Peak_Strain_ms"
]

# "Золотой стандарт" - полный список колонок для итоговой таблицы.
# Этот список гарантирует точное соответствие и порядок колонок
# в финальном файле, как в strain_template.csv.
TARGET_COLUMNS = [
    'name', 'date', 'sex', 'age', 'esv', 'edv', 'ef',
    'BAS_strain_percent', 'BAS_strain_sr_1_s', 'BAS_strain_Time_to_Peak_Strain_ms',
    'BA_strain_percent', 'BA_strain_sr_1_s', 'BA_strain_Time_to_Peak_Strain_ms',
    'BAL_strain_percent', 'BAL_strain_sr_1_s', 'BAL_strain_Time_to_Peak_Strain_ms',
    'BIL_strain_percent', 'BIL_strain_sr_1_s', 'BIL_strain_Time_to_Peak_Strain_ms',
    'BI_strain_percent', 'BI_strain_sr_1_s', 'BI_strain_Time_to_Peak_Strain_ms',
    'BIS_strain_percent', 'BIS_strain_sr_1_s', 'BIS_strain_Time_to_Peak_Strain_ms',
    'MAS_strain_percent', 'MAS_strain_sr_1_s', 'MAS_strain_Time_to_Peak_Strain_ms',
    'MA_strain_percent', 'MA_strain_sr_1_s', 'MA_strain_Time_to_Peak_Strain_ms',
    'MAL_strain_percent', 'MAL_strain_sr_1_s', 'MAL_strain_Time_to_Peak_Strain_ms',
    'MIL_strain_percent', 'MIL_strain_sr_1_s', 'MIL_strain_Time_to_Peak_Strain_ms',
    'MI_strain_percent', 'MI_strain_sr_1_s', 'MI_strain_Time_to_Peak_Strain_ms',
    'MIS_strain_percent', 'MIS_strain_sr_1_s', 'MIS_strain_Time_to_Peak_Strain_ms',
    'AAS_strain_percent', 'AAS_strain_sr_1_s', 'AAS_strain_Time_to_Peak_Strain_ms',
    'AA_strain_percent', 'AA_strain_sr_1_s', 'AA_strain_Time_to_Peak_Strain_ms',
    'AAL_strain_percent', 'AAL_strain_sr_1_s', 'AAL_strain_Time_to_Peak_Strain_ms',
    'AIL_strain_percent', 'AIL_strain_sr_1_s', 'AIL_strain_Time_to_Peak_Strain_ms',
    'AI_strain_percent', 'AI_strain_sr_1_s', 'AI_strain_Time_to_Peak_Strain_ms',
    'AIS_strain_percent', 'AIS_strain_sr_1_s', 'AIS_strain_Time_to_Peak_Strain_ms',
    'BAS_chord_attachment_0_1', 'BA_chord_attachment_0_1', 'BAL_chord_attachment_0_1',
    'BIL_chord_attachment_0_1', 'BI_chord_attachment_0_1', 'BIS_chord_attachment_0_1',
    'MAS_chord_attachment_0_1', 'MA_chord_attachment_0_1', 'MAL_chord_attachment_0_1',
    'MIL_chord_attachment_0_1', 'MI_chord_attachment_0_1', 'MIS_chord_attachment_0_1',
    'AAS_chord_attachment_0_1', 'AA_chord_attachment_0_1', 'AAL_chord_attachment_0_1',
    'AIL_chord_attachment_0_1', 'AI_chord_attachment_0_1', 'AIS_chord_attachment_0_1',
    'mid_trans_0_1', 'mid_obl_0_1', 'basal_trans_0_1', 'basal_obl_0_1',
    'mid_apical_obl_0_1', 'basal_apical_obl_0_1', 'basal_mid_obl_0_1'
]