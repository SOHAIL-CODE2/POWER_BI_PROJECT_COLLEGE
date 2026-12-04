import json
import os
import uuid

BASE_DIR = r"C:\Users\mdsoh\.gemini\antigravity\scratch\crop-production-planning"
DATA_DIR = os.path.join(BASE_DIR, "data")
PBIP_DIR = os.path.join(BASE_DIR, "powerbi")
REPORT_DIR = os.path.join(PBIP_DIR, "CropProductionPlanning.Report")
MODEL_DIR = os.path.join(PBIP_DIR, "CropProductionPlanning.SemanticModel")

os.makedirs(REPORT_DIR, exist_ok=True)
os.makedirs(MODEL_DIR, exist_ok=True)

# 1. CropProductionPlanning.pbip
pbip_content = {
    "$schema": "https://developer.microsoft.com/json-schemas/fabric/pbip/pbipProperties/1.0.0/schema.json",
    "version": "1.0",
    "artifacts": [
        {
            "report": {
                "path": "CropProductionPlanning.Report"
            }
        }
    ],
    "settings": {
        "enableAutoRecovery": True
    }
}
with open(os.path.join(PBIP_DIR, "CropProductionPlanning.pbip"), "w", encoding="utf-8") as f:
    json.dump(pbip_content, f, indent=2)

# 2. definition.pbism (version 1.0 -> uses model.bim)
pbism_content = {
    "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/semanticModel/definitionProperties/1.0.0/schema.json",
    "version": "1.0",
    "settings": {
        "qnaEnabled": True
    }
}
with open(os.path.join(MODEL_DIR, "definition.pbism"), "w", encoding="utf-8") as f:
    json.dump(pbism_content, f, indent=2)

# 3. definition.pbir (version 1.0 -> uses report.json)
pbir_content = {
    "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definitionProperties/1.0.0/schema.json",
    "version": "1.0",
    "datasetReference": {
        "byPath": {
            "path": "../CropProductionPlanning.SemanticModel"
        },
        "byConnection": None
    }
}
with open(os.path.join(REPORT_DIR, "definition.pbir"), "w", encoding="utf-8") as f:
    json.dump(pbir_content, f, indent=2)


def csv_m_expression(filename, col_types):
    filepath = os.path.join(DATA_DIR, filename).replace("\\", "\\\\")
    type_pairs = ", ".join([f'{{"{col}", {dtype}}}' for col, dtype in col_types])
    return [
        "let",
        f'    Source = Csv.Document(File.Contents("{filepath}"),[Delimiter=",", Columns={len(col_types)}, Encoding=65001, QuoteStyle=QuoteStyle.None]),',
        '    #"Promoted Headers" = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),',
        f'    #"Changed Type" = Table.TransformColumnTypes(#"Promoted Headers",{{{type_pairs}}})',
        "in",
        '    #"Changed Type"'
    ]


def make_col(name, data_type, is_hidden=False, summarize_by="none", format_string=None):
    col = {
        "name": name,
        "dataType": data_type,
        "sourceColumn": name,
        "summarizeBy": summarize_by,
    }
    if is_hidden:
        col["isHidden"] = True
    if format_string:
        col["formatString"] = format_string
    return col


# 4. model.bim (TMSL)
dim_crops_cols = [
    ("Crop_ID", "string", "type text"),
    ("Crop_Name", "string", "type text"),
    ("Category", "string", "type text"),
    ("Growth_Duration_Days", "int64", "Int64.Type"),
    ("Water_Requirement_mm", "int64", "Int64.Type"),
    ("Optimal_Temp_C", "double", "type number"),
    ("Base_Price_Per_Ton_USD", "double", "type number"),
    ("Target_Yield_Ton_Ha", "double", "type number"),
]

dim_regions_cols = [
    ("Region_ID", "string", "type text"),
    ("Region_Name", "string", "type text"),
    ("Climate_Zone", "string", "type text"),
    ("Soil_Type", "string", "type text"),
    ("Total_Arable_Ha", "int64", "Int64.Type"),
    ("Irrigation_Coverage_Pct", "double", "type number"),
]

dim_seasons_cols = [
    ("Season_ID", "string", "type text"),
    ("Season_Name", "string", "type text"),
    ("Start_Month", "string", "type text"),
    ("End_Month", "string", "type text"),
]

fact_cols = [
    ("Plan_ID", "string", "type text"),
    ("Year", "int64", "Int64.Type"),
    ("Season_ID", "string", "type text"),
    ("Region_ID", "string", "type text"),
    ("Crop_ID", "string", "type text"),
    ("Planned_Area_Ha", "double", "type number"),
    ("Actual_Area_Ha", "double", "type number"),
    ("Planned_Yield_Ton_Ha", "double", "type number"),
    ("Actual_Yield_Ton_Ha", "double", "type number"),
    ("Planned_Production_Tons", "double", "type number"),
    ("Actual_Production_Tons", "double", "type number"),
    ("Seed_Cost_USD", "double", "type number"),
    ("Fertilizer_Cost_USD", "double", "type number"),
    ("Irrigation_Cost_USD", "double", "type number"),
    ("Labor_Cost_USD", "double", "type number"),
    ("Total_Input_Cost_USD", "double", "type number"),
    ("Water_Used_Cubic_M", "double", "type number"),
    ("Rainfall_mm", "double", "type number"),
    ("Avg_Temp_C", "double", "type number"),
    ("Market_Price_USD_Ton", "double", "type number"),
    ("Revenue_USD", "double", "type number"),
    ("Net_Profit_USD", "double", "type number"),
    ("Plan_Status", "string", "type text"),
]

measures = [
    {
        "name": "Total Planned Area (Ha)",
        "expression": "SUM(fact_crop_production[Planned_Area_Ha])",
        "formatString": "#,0",
    },
    {
        "name": "Total Actual Area (Ha)",
        "expression": "SUM(fact_crop_production[Actual_Area_Ha])",
        "formatString": "#,0",
    },
    {
        "name": "Area Variance (Ha)",
        "expression": "[Total Actual Area (Ha)] - [Total Planned Area (Ha)]",
        "formatString": "+#,0;-#,0;0",
    },
    {
        "name": "Total Planned Production (Tons)",
        "expression": "SUM(fact_crop_production[Planned_Production_Tons])",
        "formatString": "#,0",
    },
    {
        "name": "Total Actual Production (Tons)",
        "expression": "SUM(fact_crop_production[Actual_Production_Tons])",
        "formatString": "#,0",
    },
    {
        "name": "Production Achievement %",
        "expression": "DIVIDE([Total Actual Production (Tons)], [Total Planned Production (Tons)], 0)",
        "formatString": "0.0%",
    },
    {
        "name": "Avg Actual Yield (Ton/Ha)",
        "expression": "DIVIDE([Total Actual Production (Tons)], [Total Actual Area (Ha)], 0)",
        "formatString": "0.00",
    },
    {
        "name": "Avg Planned Yield (Ton/Ha)",
        "expression": "DIVIDE([Total Planned Production (Tons)], [Total Planned Area (Ha)], 0)",
        "formatString": "0.00",
    },
    {
        "name": "Yield Gap (Ton/Ha)",
        "expression": "[Avg Actual Yield (Ton/Ha)] - [Avg Planned Yield (Ton/Ha)]",
        "formatString": "+0.00;-0.00;0.00",
    },
    {
        "name": "Total Input Cost ($)",
        "expression": "SUM(fact_crop_production[Total_Input_Cost_USD])",
        "formatString": "$#,0",
    },
    {
        "name": "Total Revenue ($)",
        "expression": "SUM(fact_crop_production[Revenue_USD])",
        "formatString": "$#,0",
    },
    {
        "name": "Net Profit ($)",
        "expression": "SUM(fact_crop_production[Net_Profit_USD])",
        "formatString": "$#,0",
    },
    {
        "name": "Profit Margin %",
        "expression": "DIVIDE([Net Profit ($)], [Total Revenue ($)], 0)",
        "formatString": "0.0%",
    },
    {
        "name": "ROI %",
        "expression": "DIVIDE([Net Profit ($)], [Total Input Cost ($)], 0)",
        "formatString": "0.0%",
    },
    {
        "name": "Water Productivity (Ton/1000m3)",
        "expression": "DIVIDE([Total Actual Production (Tons)] * 1000, SUM(fact_crop_production[Water_Used_Cubic_M]), 0)",
        "formatString": "0.00",
    },
]

model_bim = {
    "compatibilityLevel": 1567,
    "model": {
        "culture": "en-US",
        "dataAccessOptions": {
            "legacyRedirects": True,
            "returnErrorValuesAsNull": True,
        },
        "defaultPowerBIDataSourceVersion": "powerBI_V3",
        "tables": [
            {
                "name": "dim_crops",
                "columns": [make_col(c[0], c[1]) for c in dim_crops_cols],
                "partitions": [
                    {
                        "name": "dim_crops",
                        "mode": "import",
                        "source": {
                            "type": "m",
                            "expression": csv_m_expression("dim_crops.csv", [(c[0], c[2]) for c in dim_crops_cols]),
                        },
                    }
                ],
            },
            {
                "name": "dim_regions",
                "columns": [make_col(c[0], c[1]) for c in dim_regions_cols],
                "partitions": [
                    {
                        "name": "dim_regions",
                        "mode": "import",
                        "source": {
                            "type": "m",
                            "expression": csv_m_expression("dim_regions.csv", [(c[0], c[2]) for c in dim_regions_cols]),
                        },
                    }
                ],
            },
            {
                "name": "dim_seasons",
                "columns": [make_col(c[0], c[1]) for c in dim_seasons_cols],
                "partitions": [
                    {
                        "name": "dim_seasons",
                        "mode": "import",
                        "source": {
                            "type": "m",
                            "expression": csv_m_expression("dim_seasons.csv", [(c[0], c[2]) for c in dim_seasons_cols]),
                        },
                    }
                ],
            },
            {
                "name": "fact_crop_production",
                "columns": [
                    make_col(
                        c[0],
                        c[1],
                        summarize_by="sum" if c[1] in ("double", "int64") and c[0] != "Year" else "none",
                    )
                    for c in fact_cols
                ],
                "measures": measures,
                "partitions": [
                    {
                        "name": "fact_crop_production",
                        "mode": "import",
                        "source": {
                            "type": "m",
                            "expression": csv_m_expression("fact_crop_production.csv", [(c[0], c[2]) for c in fact_cols]),
                        },
                    }
                ],
            },
        ],
        "relationships": [
            {
                "name": str(uuid.uuid4()),
                "fromTable": "fact_crop_production",
                "fromColumn": "Crop_ID",
                "toTable": "dim_crops",
                "toColumn": "Crop_ID",
            },
            {
                "name": str(uuid.uuid4()),
                "fromTable": "fact_crop_production",
                "fromColumn": "Region_ID",
                "toTable": "dim_regions",
                "toColumn": "Region_ID",
            },
            {
                "name": str(uuid.uuid4()),
                "fromTable": "fact_crop_production",
                "fromColumn": "Season_ID",
                "toTable": "dim_seasons",
                "toColumn": "Season_ID",
            },
        ],
    },
}

with open(os.path.join(MODEL_DIR, "model.bim"), "w", encoding="utf-8") as f:
    json.dump(model_bim, f, indent=2)


# Helpers for report.json visuals
def col_expr(entity, prop):
    return {"Column": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": prop}}


def meas_expr(entity, prop):
    return {"Measure": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": prop}}


def make_card(x, y, w, h, z, measure_name, title_text):
    cfg = {
        "name": uuid.uuid4().hex[:20],
        "layouts": [{"id": 0, "position": {"x": x, "y": y, "z": z, "width": w, "height": h, "tabOrder": z}}],
        "singleVisual": {
            "visualType": "card",
            "projections": {"Values": [{"queryRef": f"fact_crop_production.{measure_name}"}]},
            "prototypeQuery": {
                "Version": 2,
                "From": [{"Name": "f", "Entity": "fact_crop_production", "Type": 0}],
                "Select": [
                    {
                        "Measure": {"Expression": {"SourceRef": {"Source": "f"}}, "Property": measure_name},
                        "Name": f"fact_crop_production.{measure_name}",
                    }
                ],
            },
            "vcObjects": {
                "title": [{"properties": {"show": {"expr": {"Literal": {"Value": "true"}}}, "text": {"expr": {"Literal": {"Value": f"'{title_text}'"}}}}}],
                "background": [{"properties": {"show": {"expr": {"Literal": {"Value": "true"}}}, "color": {"solid": {"color": {"expr": {"Literal": {"Value": "'#FFFFFF'"}}}}}}}],
                "border": [{"properties": {"show": {"expr": {"Literal": {"Value": "true"}}}, "color": {"solid": {"color": {"expr": {"Literal": {"Value": "'#D9E2EC'"}}}}}, "radius": {"expr": {"Literal": {"Value": "8D"}}}}}],
            },
        },
    }
    return {
        "x": x,
        "y": y,
        "z": z,
        "width": w,
        "height": h,
        "config": json.dumps(cfg),
        "filters": "[]",
    }


def make_slicer(x, y, w, h, z, entity, col_name, title_text):
    cfg = {
        "name": uuid.uuid4().hex[:20],
        "layouts": [{"id": 0, "position": {"x": x, "y": y, "z": z, "width": w, "height": h, "tabOrder": z}}],
        "singleVisual": {
            "visualType": "slicer",
            "projections": {"Values": [{"queryRef": f"{entity}.{col_name}", "active": True}]},
            "prototypeQuery": {
                "Version": 2,
                "From": [{"Name": "e", "Entity": entity, "Type": 0}],
                "Select": [
                    {
                        "Column": {"Expression": {"SourceRef": {"Source": "e"}}, "Property": col_name},
                        "Name": f"{entity}.{col_name}",
                    }
                ],
            },
            "objects": {
                "data": [{"properties": {"mode": {"expr": {"Literal": {"Value": "'Dropdown'"}}}}}],
                "general": [{"properties": {"filter": {"filter": {"Version": 2}}}}],
            },
            "vcObjects": {
                "title": [{"properties": {"show": {"expr": {"Literal": {"Value": "true"}}}, "text": {"expr": {"Literal": {"Value": f"'{title_text}'"}}}}}],
                "background": [{"properties": {"show": {"expr": {"Literal": {"Value": "true"}}}, "color": {"solid": {"color": {"expr": {"Literal": {"Value": "'#FFFFFF'"}}}}}}}],
                "border": [{"properties": {"show": {"expr": {"Literal": {"Value": "true"}}}, "color": {"solid": {"color": {"expr": {"Literal": {"Value": "'#D9E2EC'"}}}}}, "radius": {"expr": {"Literal": {"Value": "6D"}}}}}],
            },
        },
    }
    return {"x": x, "y": y, "z": z, "width": w, "height": h, "config": json.dumps(cfg), "filters": "[]"}


def make_chart(x, y, w, h, z, visual_type, cat_entity, cat_col, val_measures, title_text, series_entity=None, series_col=None):
    from_list = [{"Name": "c", "Entity": cat_entity, "Type": 0}]
    if cat_entity != "fact_crop_production":
        from_list.append({"Name": "f", "Entity": "fact_crop_production", "Type": 0})
        f_alias = "f"
    else:
        f_alias = "c"

    select_list = [
        {
            "Column": {"Expression": {"SourceRef": {"Source": "c"}}, "Property": cat_col},
            "Name": f"{cat_entity}.{cat_col}",
        }
    ]
    projections = {
        "Category": [{"queryRef": f"{cat_entity}.{cat_col}", "active": True}],
        "Y": [],
    }
    for m in val_measures:
        select_list.append(
            {
                "Measure": {"Expression": {"SourceRef": {"Source": f_alias}}, "Property": m},
                "Name": f"fact_crop_production.{m}",
            }
        )
        projections["Y"].append({"queryRef": f"fact_crop_production.{m}"})

    if series_entity and series_col:
        s_alias = "s"
        if series_entity == cat_entity:
            s_alias = "c"
        elif series_entity == "fact_crop_production":
            s_alias = f_alias
        else:
            from_list.append({"Name": s_alias, "Entity": series_entity, "Type": 0})
        select_list.append(
            {
                "Column": {"Expression": {"SourceRef": {"Source": s_alias}}, "Property": series_col},
                "Name": f"{series_entity}.{series_col}",
            }
        )
        projections["Series"] = [{"queryRef": f"{series_entity}.{series_col}"}]

    cfg = {
        "name": uuid.uuid4().hex[:20],
        "layouts": [{"id": 0, "position": {"x": x, "y": y, "z": z, "width": w, "height": h, "tabOrder": z}}],
        "singleVisual": {
            "visualType": visual_type,
            "projections": projections,
            "prototypeQuery": {
                "Version": 2,
                "From": from_list,
                "Select": select_list,
            },
            "vcObjects": {
                "title": [{"properties": {"show": {"expr": {"Literal": {"Value": "true"}}}, "text": {"expr": {"Literal": {"Value": f"'{title_text}'"}}}}}],
                "background": [{"properties": {"show": {"expr": {"Literal": {"Value": "true"}}}, "color": {"solid": {"color": {"expr": {"Literal": {"Value": "'#FFFFFF'"}}}}}}}],
                "border": [{"properties": {"show": {"expr": {"Literal": {"Value": "true"}}}, "color": {"solid": {"color": {"expr": {"Literal": {"Value": "'#D9E2EC'"}}}}}, "radius": {"expr": {"Literal": {"Value": "8D"}}}}}],
            },
        },
    }
    return {"x": x, "y": y, "z": z, "width": w, "height": h, "config": json.dumps(cfg), "filters": "[]"}


def make_table(x, y, w, h, z, cols_spec, meas_spec, title_text):
    from_map = {}
    from_list = []
    select_list = []
    values_proj = []

    def get_alias(ent):
        if ent not in from_map:
            alias = f"t{len(from_map)}"
            from_map[ent] = alias
            from_list.append({"Name": alias, "Entity": ent, "Type": 0})
        return from_map[ent]

    for ent, col in cols_spec:
        al = get_alias(ent)
        select_list.append({"Column": {"Expression": {"SourceRef": {"Source": al}}, "Property": col}, "Name": f"{ent}.{col}"})
        values_proj.append({"queryRef": f"{ent}.{col}"})

    for m in meas_spec:
        al = get_alias("fact_crop_production")
        select_list.append({"Measure": {"Expression": {"SourceRef": {"Source": al}}, "Property": m}, "Name": f"fact_crop_production.{m}"})
        values_proj.append({"queryRef": f"fact_crop_production.{m}"})

    cfg = {
        "name": uuid.uuid4().hex[:20],
        "layouts": [{"id": 0, "position": {"x": x, "y": y, "z": z, "width": w, "height": h, "tabOrder": z}}],
        "singleVisual": {
            "visualType": "tableEx",
            "projections": {"Values": values_proj},
            "prototypeQuery": {
                "Version": 2,
                "From": from_list,
                "Select": select_list,
            },
            "vcObjects": {
                "title": [{"properties": {"show": {"expr": {"Literal": {"Value": "true"}}}, "text": {"expr": {"Literal": {"Value": f"'{title_text}'"}}}}}],
                "background": [{"properties": {"show": {"expr": {"Literal": {"Value": "true"}}}, "color": {"solid": {"color": {"expr": {"Literal": {"Value": "'#FFFFFF'"}}}}}}}],
                "border": [{"properties": {"show": {"expr": {"Literal": {"Value": "true"}}}, "color": {"solid": {"color": {"expr": {"Literal": {"Value": "'#D9E2EC'"}}}}}, "radius": {"expr": {"Literal": {"Value": "8D"}}}}}],
            },
        },
    }
    return {"x": x, "y": y, "z": z, "width": w, "height": h, "config": json.dumps(cfg), "filters": "[]"}


def make_textbox(x, y, w, h, z, text):
    cfg = {
        "name": uuid.uuid4().hex[:20],
        "layouts": [{"id": 0, "position": {"x": x, "y": y, "z": z, "width": w, "height": h, "tabOrder": z}}],
        "singleVisual": {
            "visualType": "textbox",
            "drillFilterOtherVisuals": True,
            "objects": {
                "general": [
                    {
                        "properties": {
                            "paragraphs": [
                                {
                                    "textRuns": [
                                        {
                                            "value": text,
                                            "textStyle": {
                                                "fontWeight": "bold",
                                                "fontSize": "18pt",
                                                "color": "#1B4332",
                                            },
                                        }
                                    ]
                                }
                            ]
                        }
                    }
                ]
            },
        },
    }
    return {"x": x, "y": y, "z": z, "width": w, "height": h, "config": json.dumps(cfg), "filters": "[]"}


# Page 1: Executive Overview (1280x720)
p1_visuals = [
    make_textbox(20, 12, 600, 42, 0, "Crop Production Planning — Executive Overview"),
    make_slicer(640, 12, 190, 52, 1, "fact_crop_production", "Year", "Year"),
    make_slicer(845, 12, 200, 52, 2, "dim_seasons", "Season_Name", "Season"),
    make_slicer(1060, 12, 200, 52, 3, "dim_regions", "Region_Name", "Region"),
    make_card(20, 74, 240, 95, 4, "Total Actual Production (Tons)", "Actual Production (Tons)"),
    make_card(270, 74, 240, 95, 5, "Production Achievement %", "Plan Achievement %"),
    make_card(520, 74, 240, 95, 6, "Total Actual Area (Ha)", "Cultivated Area (Ha)"),
    make_card(770, 74, 240, 95, 7, "Net Profit ($)", "Net Profit ($)"),
    make_card(1020, 74, 240, 95, 8, "Profit Margin %", "Profit Margin %"),
    make_chart(20, 182, 610, 260, 9, "clusteredBarChart", "dim_crops", "Crop_Name", ["Total Planned Production (Tons)", "Total Actual Production (Tons)"], "Planned vs Actual Production by Crop"),
    make_chart(645, 182, 615, 260, 10, "clusteredColumnChart", "fact_crop_production", "Year", ["Total Planned Production (Tons)", "Total Actual Production (Tons)"], "Annual Production Trend (Planned vs Actual)"),
    make_chart(20, 455, 420, 250, 11, "donutChart", "dim_crops", "Category", ["Total Actual Production (Tons)"], "Production Share by Crop Category"),
    make_chart(455, 455, 805, 250, 12, "clusteredColumnChart", "dim_regions", "Region_Name", ["Total Actual Production (Tons)", "Net Profit ($)"], "Regional Production & Profitability"),
]

# Page 2: Financial & Resource Analysis
p2_visuals = [
    make_textbox(20, 12, 600, 42, 0, "Financial & Resource Efficiency Analysis"),
    make_slicer(640, 12, 190, 52, 1, "fact_crop_production", "Year", "Year"),
    make_slicer(845, 12, 200, 52, 2, "dim_crops", "Category", "Crop Category"),
    make_slicer(1060, 12, 200, 52, 3, "dim_regions", "Region_Name", "Region"),
    make_card(20, 74, 240, 95, 4, "Total Revenue ($)", "Total Revenue ($)"),
    make_card(270, 74, 240, 95, 5, "Total Input Cost ($)", "Total Input Cost ($)"),
    make_card(520, 74, 240, 95, 6, "ROI %", "Return on Investment (ROI %)"),
    make_card(770, 74, 240, 95, 7, "Avg Actual Yield (Ton/Ha)", "Avg Yield (Ton/Ha)"),
    make_card(1020, 74, 240, 95, 8, "Water Productivity (Ton/1000m3)", "Water Productivity"),
    make_chart(20, 182, 610, 260, 9, "clusteredBarChart", "dim_crops", "Crop_Name", ["Net Profit ($)", "Total Input Cost ($)"], "Net Profit vs Input Cost by Crop"),
    make_chart(645, 182, 615, 260, 10, "lineChart", "fact_crop_production", "Year", ["Total Revenue ($)", "Total Input Cost ($)", "Net Profit ($)"], "5-Year Financial Performance Trend"),
    make_table(
        20,
        455,
        1240,
        250,
        11,
        [("dim_crops", "Crop_Name"), ("dim_crops", "Category"), ("dim_regions", "Region_Name")],
        ["Total Actual Area (Ha)", "Avg Actual Yield (Ton/Ha)", "Total Input Cost ($)", "Total Revenue ($)", "Net Profit ($)", "ROI %"],
        "Crop & Region Financial Breakdown",
    ),
]

# Page 3: Seasonal & Regional Planning
p3_visuals = [
    make_textbox(20, 12, 600, 42, 0, "Seasonal & Regional Production Planning"),
    make_slicer(640, 12, 190, 52, 1, "fact_crop_production", "Year", "Year"),
    make_slicer(845, 12, 200, 52, 2, "dim_seasons", "Season_Name", "Season"),
    make_slicer(1060, 12, 200, 52, 3, "fact_crop_production", "Plan_Status", "Plan Status"),
    make_chart(20, 74, 610, 290, 4, "clusteredColumnChart", "dim_seasons", "Season_Name", ["Total Planned Production (Tons)", "Total Actual Production (Tons)"], "Seasonal Production: Planned vs Actual"),
    make_chart(645, 74, 615, 290, 5, "clusteredBarChart", "dim_regions", "Region_Name", ["Production Achievement %", "Yield Gap (Ton/Ha)"], "Regional Plan Achievement & Yield Gap"),
    make_table(
        20,
        378,
        1240,
        325,
        6,
        [("fact_crop_production", "Plan_ID"), ("fact_crop_production", "Year"), ("dim_seasons", "Season_Name"), ("dim_regions", "Region_Name"), ("dim_crops", "Crop_Name"), ("fact_crop_production", "Plan_Status")],
        ["Total Planned Area (Ha)", "Total Actual Area (Ha)", "Total Planned Production (Tons)", "Total Actual Production (Tons)", "Production Achievement %", "Net Profit ($)"],
        "Detailed Production Plan Execution Log",
    ),
]

report_json = {
    "config": json.dumps({
        "version": "5.53",
        "themeCollection": {
            "baseTheme": {"name": "CY24SU06", "version": "5.53", "type": 2}
        },
        "activeSectionIndex": 0,
        "defaultDrillFilterOtherVisuals": True,
        "settings": {
            "useNewFilterPaneExperience": True,
            "allowChangeFilterTypes": True,
            "useStylableVisualContainerHeader": True,
            "exportDataMode": 1,
        },
    }),
    "layoutOptimization": 0,
    "resourcePackages": [],
    "sections": [
        {
            "id": 0,
            "name": "ReportSection1",
            "displayName": "Executive Overview",
            "width": 1280,
            "height": 720,
            "displayOption": 1,
            "visualContainers": p1_visuals,
            "filters": "[]",
            "ordinal": 0,
        },
        {
            "id": 1,
            "name": "ReportSection2",
            "displayName": "Financial & Resource Analysis",
            "width": 1280,
            "height": 720,
            "displayOption": 1,
            "visualContainers": p2_visuals,
            "filters": "[]",
            "ordinal": 1,
        },
        {
            "id": 2,
            "name": "ReportSection3",
            "displayName": "Seasonal & Regional Planning",
            "width": 1280,
            "height": 720,
            "displayOption": 1,
            "visualContainers": p3_visuals,
            "filters": "[]",
            "ordinal": 2,
        },
    ],
}

with open(os.path.join(REPORT_DIR, "report.json"), "w", encoding="utf-8") as f:
    json.dump(report_json, f, indent=2)

print("Successfully generated Power BI Project (.pbip) at:", PBIP_DIR)
