import json
import os

import pandas as pd
import plotly.express as px
import streamlit as st

DATA_PATH = "data.csv"  # user can change this

BLUEPRINT_JSON = r"""
{
  "meta": {
    "role_narrative": "VP of Sales overseeing revenue, margin, and customer growth across products, segments, and regions.",
    "primary_anxiety": "Flying blind on which customers, products, and deals are truly profitable versus those quietly eroding margin.",
    "success_state": "Each week they can clearly see whether revenue, profit, and margin are on track, which segments are driving results, and where to intervene early.",
    "update_frequency": "daily",
    "complexity_tolerance": "medium",
    "workflow_modes": [
      "Daily performance check-in",
      "Weekly territory and segment review",
      "Monthly profitability and pricing review",
      "Risk monitoring for unprofitable orders and discounts"
    ],
    "user_needs": {
      "core_jobs": [
        "Monitor top-line sales, profit, and order volume over time.",
        "Understand which customer segments, regions, and product categories drive revenue and profit.",
        "Spot margin erosion from discounting, shipping costs, or low-margin products.",
        "See which customers and products deserve more sales focus versus de-prioritization.",
        "Quickly drill into specific orders and customers when questions come up."
      ],
      "key_decisions": [
        "Where to focus sales effort by segment, region, and product.",
        "How to adjust discounting and pricing policies by customer and product.",
        "Which accounts and product lines to prioritize, protect, or phase down.",
        "When to escalate fulfillment and shipping issues that hurt profitability or service levels."
      ],
      "failure_modes": [
        "Discovering margin erosion only at quarter-end instead of catching it in time to act.",
        "Over-investing in low-profit customers or products because top-line revenue looked good.",
        "Letting operational and shipping costs silently consume profit on key deals.",
        "Missing patterns in unprofitable orders because the underlying data is too granular and messy."
      ],
      "usage_contexts": [
        "solo_working",
        "live_meeting_share",
        "asynchronous_report",
        "exec_glance"
      ]
    }
  },
  "dataset": {
    "columns": [
      {
        "name": "Row ID",
        "type_guess": "numeric",
        "role": "id",
        "notes": "Unique row identifier; not meaningful for business analysis beyond row-level uniqueness."
      },
      {
        "name": "Order ID",
        "type_guess": "numeric",
        "role": "id",
        "notes": "Identifier for an order; multiple rows may share the same order if it has multiple line items."
      },
      {
        "name": "Order Date",
        "type_guess": "datetime",
        "role": "time_backbone",
        "notes": "Date when the order was placed; the primary time dimension for sales performance."
      },
      {
        "name": "Order Priority",
        "type_guess": "categorical",
        "role": "status_flag",
        "notes": "Priority level of the order (e.g., Low, Medium, High, Critical, Not Specified); useful for service and risk analysis."
      },
      {
        "name": "Order Quantity",
        "type_guess": "numeric",
        "role": "metric_volume",
        "notes": "Number of units in the line item or order; key volume measure."
      },
      {
        "name": "Sales",
        "type_guess": "currency",
        "role": "metric_value",
        "notes": "Revenue for the line item or order, likely in a single consistent currency."
      },
      {
        "name": "Discount",
        "type_guess": "numeric",
        "role": "metric_ratio",
        "notes": "Discount rate applied on the line or order, represented as a fraction (e.g., 0.07 for 7%)."
      },
      {
        "name": "Ship Mode",
        "type_guess": "categorical",
        "role": "segment",
        "notes": "Shipping method used (e.g., Regular Air, Express Air, Delivery Truck); relevant for service and cost trade-offs."
      },
      {
        "name": "Profit",
        "type_guess": "currency",
        "role": "metric_value",
        "notes": "Profit for the line item or order; can be negative on unprofitable orders."
      },
      {
        "name": "Unit Price",
        "type_guess": "currency",
        "role": "metric_value",
        "notes": "Per-unit selling price; useful for pricing and margin analysis."
      },
      {
        "name": "Shipping Cost",
        "type_guess": "currency",
        "role": "metric_value",
        "notes": "Shipping cost incurred for the order or line item; important for understanding net profitability."
      },
      {
        "name": "Customer Name",
        "type_guess": "text",
        "role": "id",
        "notes": "Customer identifier; high-cardinality and used for account-level analysis."
      },
      {
        "name": "Province",
        "type_guess": "categorical",
        "role": "geo",
        "notes": "Sub-national geography; may be used for regional breakdowns within countries."
      },
      {
        "name": "Region",
        "type_guess": "categorical",
        "role": "geo",
        "notes": "Broad geographic region; useful for territory and regional performance analysis."
      },
      {
        "name": "Customer Segment",
        "type_guess": "categorical",
        "role": "segment",
        "notes": "Customer segment (e.g., Consumer, Corporate, Home Office, Small Business)."
      },
      {
        "name": "Product Category",
        "type_guess": "categorical",
        "role": "product",
        "notes": "High-level product grouping such as Office Supplies, Furniture, or Technology."
      },
      {
        "name": "Product Sub-Category",
        "type_guess": "categorical",
        "role": "product",
        "notes": "More granular product grouping beneath Product Category."
      },
      {
        "name": "Product Name",
        "type_guess": "text",
        "role": "product",
        "notes": "Specific product description; long labels and many unique values."
      },
      {
        "name": "Product Container",
        "type_guess": "categorical",
        "role": "segment",
        "notes": "Packaging or container type (e.g., Small Box, Jumbo Drum); useful for logistics-oriented analysis."
      },
      {
        "name": "Product Base Margin",
        "type_guess": "numeric",
        "role": "metric_ratio",
        "notes": "Baseline product margin percentage; compares underlying product economics to realized profit."
      },
      {
        "name": "Ship Date",
        "type_guess": "datetime",
        "role": "time_backbone",
        "notes": "Date when the order was shipped; allows analysis of timing and operational performance when combined with Order Date."
      }
    ],
    "hazards": {
      "long_label_columns": [
        "Product Name"
      ],
      "high_cardinality_columns": [
        "Row ID",
        "Order ID",
        "Customer Name",
        "Product Name"
      ],
      "possible_multi_currency": false,
      "messy_datetime": false,
      "encoding_risk": "medium",
      "other_notes": "Negative Profit values indicate loss-making orders; data may include repeated Order IDs across multiple product lines, requiring aggregation at the order or customer level for some analyses."
    },
    "type_handling_guidance": {
      "numeric_like": "Treat columns that mostly look numeric as numbers; strip thousands separators and handle decimal marks consistently.",
      "currency_like": "Treat Sales, Profit, Unit Price, and Shipping Cost as currency; parse to numeric and format with a consistent currency symbol. Avoid cross-currency aggregation if additional currencies are later introduced without FX rates.",
      "datetime_like": "Treat Order Date and Ship Date as datetime; parse in a consistent month/day/year format and enable standard date hierarchies (day, week, month, quarter, year).",
      "boolean_like": "If any columns are later introduced with yes/no, true/false, or 0/1 patterns, treat them as booleans when thresholding unprofitable orders or flags.",
      "category_like": "Treat Order Priority, Ship Mode, Province, Region, Customer Segment, Product Category, Product Sub-Category, and Product Container as categorical with controlled lists; handle Customer Name and Product Name as high-cardinality categories for top-N style views."
    }
  },
  "metrics": {
    "Total Sales": {
      "source_column": "Sales",
      "aggregation": "sum",
      "filter": null,
      "format": "currency_compact",
      "notes": "Total revenue over the filtered set."
    },
    "Total Profit": {
      "source_column": "Profit",
      "aggregation": "sum",
      "filter": null,
      "format": "currency_compact",
      "notes": "Total profit (can be negative when loss-making orders are included)."
    },
    "Total Orders": {
      "source_column": "Order ID",
      "aggregation": "count_distinct",
      "filter": null,
      "format": "integer",
      "notes": "Number of unique orders in the filtered set."
    },
    "Total Units Sold": {
      "source_column": "Order Quantity",
      "aggregation": "sum",
      "filter": null,
      "format": "integer",
      "notes": "Total units sold across all orders in the filtered set."
    },
    "Average Discount": {
      "source_column": "Discount",
      "aggregation": "mean",
      "filter": null,
      "format": "percent",
      "notes": "Average discount rate across all rows in the filtered set."
    },
    "Average Order Value": {
      "source_column": "Sales",
      "aggregation": "mean",
      "filter": null,
      "format": "currency",
      "notes": "Average sales per order; can be computed as total sales divided by distinct order count."
    },
    "Average Profit per Order": {
      "source_column": "Profit",
      "aggregation": "mean",
      "filter": null,
      "format": "currency",
      "notes": "Average profit per order; useful for quickly assessing profitability at the order level."
    },
    "Average Product Base Margin": {
      "source_column": "Product Base Margin",
      "aggregation": "mean",
      "filter": null,
      "format": "percent",
      "notes": "Average baseline margin across products in the filtered set."
    },
    "Total Shipping Cost": {
      "source_column": "Shipping Cost",
      "aggregation": "sum",
      "filter": null,
      "format": "currency_compact",
      "notes": "Total shipping costs across the filtered orders."
    },
    "Average Shipping Cost per Order": {
      "source_column": "Shipping Cost",
      "aggregation": "mean",
      "filter": null,
      "format": "currency",
      "notes": "Average shipping cost per row or per order; can be compared with Average Order Value to understand cost ratios."
    },
    "Average Unit Price": {
      "source_column": "Unit Price",
      "aggregation": "mean",
      "filter": null,
      "format": "currency",
      "notes": "Average unit selling price across sold items in the filtered set."
    }
  },
  "filters": [
    {
      "id": "date_range",
      "label": "Order date range",
      "column": "Order Date",
      "type": "date_range",
      "notes": "Primary time window for all views; most charts should respect this filter."
    },
    {
      "id": "customer_segment",
      "label": "Customer segment",
      "column": "Customer Segment",
      "type": "multi_select",
      "notes": "Filter by customer segment (e.g., Consumer, Corporate, Home Office, Small Business)."
    },
    {
      "id": "region",
      "label": "Region",
      "column": "Region",
      "type": "multi_select",
      "notes": "Filter to specific regions or territories as needed."
    },
    {
      "id": "product_category",
      "label": "Product category",
      "column": "Product Category",
      "type": "multi_select",
      "notes": "Limit analysis to specific product categories."
    },
    {
      "id": "order_priority",
      "label": "Order priority",
      "column": "Order Priority",
      "type": "multi_select",
      "notes": "Focus on specific priority levels to examine service and risk trade-offs."
    },
    {
      "id": "ship_mode",
      "label": "Ship mode",
      "column": "Ship Mode",
      "type": "multi_select",
      "notes": "Analyze performance and cost patterns by shipping mode."
    }
  ],
  "views": [
    {
      "id": "overview",
      "title": "Revenue & Profit Overview",
      "purpose": "Provide a daily operating picture of revenue, profit, margin, and order volume so the VP of Sales can see whether the business is on track.",
      "served_needs": [
        "Monitor top-line sales, profit, and order volume over time.",
        "See quickly whether revenue and profit are on or off plan for the selected period.",
        "Provide an exec-ready snapshot for check-ins and leadership reviews."
      ],
      "filters": [
        "date_range",
        "customer_segment",
        "region",
        "product_category"
      ],
      "panels": [
        {
          "id": "overview_kpi_row",
          "title": "Top KPIs",
          "lane": "health",
          "question": "Are revenue, profit, and margin healthy for the selected period?",
          "chart_type": "kpi_row",
          "served_needs": [
            "Monitor top-line sales, profit, and order volume over time."
          ],
          "inputs": {
            "x": null,
            "y_metrics": [
              "Total Sales",
              "Total Profit",
              "Total Orders",
              "Total Units Sold",
              "Average Order Value",
              "Average Discount",
              "Average Product Base Margin"
            ],
            "group_by": null,
            "color_by": null,
            "columns": null
          },
          "readability": {
            "top_n": null,
            "grouping_column": null,
            "other_bucket": false,
            "label_strategy": "standard"
          },
          "notes": "Display these as large tiles at the top of the overview view with clear up/down indicators relative to a prior comparable period, if available."
        },
        {
          "id": "sales_profit_trend",
          "title": "Sales and Profit Trend",
          "lane": "health",
          "question": "How are sales and profit trending over time within the selected window?",
          "chart_type": "line",
          "served_needs": [
            "Monitor top-line sales, profit, and order volume over time."
          ],
          "inputs": {
            "x": "Order Date",
            "y_metrics": [
              "Total Sales",
              "Total Profit"
            ],
            "group_by": null,
            "color_by": null,
            "columns": null
          },
          "readability": {
            "top_n": null,
            "grouping_column": "Order Date",
            "other_bucket": false,
            "label_strategy": "time_compact"
          },
          "notes": "Aggregate by a sensible time grain (e.g., week or month depending on full dataset span) and overlay sales and profit for quick visual comparison."
        },
        {
          "id": "volume_trend",
          "title": "Orders and Units Over Time",
          "lane": "health",
          "question": "Is sales volume growing, stable, or declining over the selected period?",
          "chart_type": "area",
          "served_needs": [
            "Monitor top-line sales, profit, and order volume over time."
          ],
          "inputs": {
            "x": "Order Date",
            "y_metrics": [
              "Total Orders",
              "Total Units Sold"
            ],
            "group_by": null,
            "color_by": null,
            "columns": null
          },
          "readability": {
            "top_n": null,
            "grouping_column": "Order Date",
            "other_bucket": false,
            "label_strategy": "time_compact"
          },
          "notes": "Stack or overlay orders and units to show whether growth in revenue is volume-driven or ticket-size-driven."
        },
        {
          "id": "sales_by_segment",
          "title": "Sales by Customer Segment",
          "lane": "driver",
          "question": "Which customer segments are driving revenue?",
          "chart_type": "bar",
          "served_needs": [
            "Understand which customer segments, regions, and product categories drive revenue and profit."
          ],
          "inputs": {
            "x": "Customer Segment",
            "y_metrics": [
              "Total Sales"
            ],
            "group_by": null,
            "color_by": "Customer Segment",
            "columns": null
          },
          "readability": {
            "top_n": null,
            "grouping_column": "Customer Segment",
            "other_bucket": false,
            "label_strategy": "standard"
          },
          "notes": "Show total sales by customer segment; sorted descending to highlight top-contributing segments."
        },
        {
          "id": "sales_share_by_category",
          "title": "Sales Share by Product Category",
          "lane": "distribution",
          "question": "How is revenue distributed across product categories?",
          "chart_type": "donut",
          "served_needs": [
            "Understand which customer segments, regions, and product categories drive revenue and profit."
          ],
          "inputs": {
            "x": "Product Category",
            "y_metrics": [
              "Total Sales"
            ],
            "group_by": null,
            "color_by": "Product Category",
            "columns": null
          },
          "readability": {
            "top_n": null,
            "grouping_column": "Product Category",
            "other_bucket": false,
            "label_strategy": "standard"
          },
          "notes": "Donut chart showing relative share of total sales by product category for the filtered set."
        }
      ]
    },
    {
      "id": "customer_product_drivers",
      "title": "Customer & Product Drivers",
      "purpose": "Reveal which customers, regions, and products generate the most revenue and profit, and how that mix looks across the portfolio.",
      "served_needs": [
        "Understand which customer segments, regions, and product categories drive revenue and profit.",
        "See which customers and products deserve more sales focus versus de-prioritization."
      ],
      "filters": [
        "date_range",
        "customer_segment",
        "region",
        "product_category"
      ],
      "panels": [
        {
          "id": "top_customers_table",
          "title": "Top Customers by Sales and Profit",
          "lane": "exploration",
          "question": "Which customers are the biggest contributors to sales and profit?",
          "chart_type": "table",
          "served_needs": [
            "See which customers and products deserve more sales focus versus de-prioritization."
          ],
          "inputs": {
            "x": null,
            "y_metrics": null,
            "group_by": "Customer Name",
            "color_by": null,
            "columns": [
              "Customer Name",
              "Region",
              "Customer Segment",
              "Total Sales",
              "Total Profit",
              "Average Discount"
            ]
          },
          "readability": {
            "top_n": 50,
            "grouping_column": "Customer Name",
            "other_bucket": false,
            "label_strategy": "truncate_long"
          },
          "notes": "Aggregate by customer; sort by Total Sales or Total Profit. Allow click-through from rows into an order-level drilldown if supported."
        },
        {
          "id": "sales_by_region_segment",
          "title": "Sales by Region and Segment",
          "lane": "distribution",
          "question": "How does sales performance vary across regions and customer segments?",
          "chart_type": "heatmap",
          "served_needs": [
            "Understand which customer segments, regions, and product categories drive revenue and profit."
          ],
          "inputs": {
            "x": "Region",
            "y_metrics": [
              "Total Sales"
            ],
            "group_by": "Customer Segment",
            "color_by": "Customer Segment",
            "columns": null
          },
          "readability": {
            "top_n": null,
            "grouping_column": "Region",
            "other_bucket": false,
            "label_strategy": "standard"
          },
          "notes": "Matrix/heatmap-style view of Total Sales by Region and Customer Segment to highlight territory opportunities."
        },
        {
          "id": "sales_by_product_category",
          "title": "Sales by Product Category",
          "lane": "driver",
          "question": "Which product categories contribute most to sales?",
          "chart_type": "horizontal_bar",
          "served_needs": [
            "Understand which customer segments, regions, and product categories drive revenue and profit."
          ],
          "inputs": {
            "x": "Product Category",
            "y_metrics": [
              "Total Sales"
            ],
            "group_by": null,
            "color_by": "Product Category",
            "columns": null
          },
          "readability": {
            "top_n": null,
            "grouping_column": "Product Category",
            "other_bucket": false,
            "label_strategy": "standard"
          },
          "notes": "Horizontal bars, sorted by Total Sales, to emphasize the ranking of categories."
        },
        {
          "id": "profit_by_product_subcategory",
          "title": "Profit by Product Sub-Category",
          "lane": "driver",
          "question": "Which product sub-categories are most and least profitable?",
          "chart_type": "horizontal_bar",
          "served_needs": [
            "Understand which customer segments, regions, and product categories drive revenue and profit.",
            "Spot margin erosion from discounting, shipping costs, or low-margin products."
          ],
          "inputs": {
            "x": "Product Sub-Category",
            "y_metrics": [
              "Total Profit"
            ],
            "group_by": null,
            "color_by": "Product Sub-Category",
            "columns": null
          },
          "readability": {
            "top_n": 20,
            "grouping_column": "Product Sub-Category",
            "other_bucket": true,
            "label_strategy": "truncate_long"
          },
          "notes": "Show top and bottom sub-categories by Total Profit; the Forge can optionally split into separate views for best and worst performers."
        },
        {
          "id": "product_margin_scatter",
          "title": "Product Margin vs Sales",
          "lane": "driver",
          "question": "Which products combine high margin with high sales?",
          "chart_type": "scatter",
          "served_needs": [
            "See which customers and products deserve more sales focus versus de-prioritization.",
            "Spot margin erosion from discounting, shipping costs, or low-margin products."
          ],
          "inputs": {
            "x": "Product Base Margin",
            "y_metrics": [
              "Total Sales"
            ],
            "group_by": "Product Category",
            "color_by": "Product Category",
            "columns": null
          },
          "readability": {
            "top_n": null,
            "grouping_column": "Product Category",
            "other_bucket": false,
            "label_strategy": "standard"
          },
          "notes": "Aggregate sales by Product Name or Product Sub-Category and plot Total Sales against Product Base Margin. High sales and high margin items are candidates for focused selling; low-margin items with high sales warrant pricing review."
        }
      ]
    },
    {
      "id": "profitability_risk",
      "title": "Discounting & Profitability Risk",
      "purpose": "Highlight where discounts, shipping costs, and product economics are undermining profit so the VP of Sales can intervene before quarter-end.",
      "served_needs": [
        "Spot margin erosion from discounting, shipping costs, or low-margin products.",
        "Avoid discovering margin erosion only at quarter-end instead of catching it in time to act."
      ],
      "filters": [
        "date_range",
        "customer_segment",
        "region",
        "product_category",
        "order_priority",
        "ship_mode"
      ],
      "panels": [
        {
          "id": "profitability_kpi_row",
          "title": "Profitability & Cost KPIs",
          "lane": "health",
          "question": "What is the overall profitability and cost posture for the filtered period?",
          "chart_type": "kpi_row",
          "served_needs": [
            "Spot margin erosion from discounting, shipping costs, or low-margin products."
          ],
          "inputs": {
            "x": null,
            "y_metrics": [
              "Total Profit",
              "Average Product Base Margin",
              "Average Discount",
              "Total Shipping Cost",
              "Average Shipping Cost per Order"
            ],
            "group_by": null,
            "color_by": null,
            "columns": null
          },
          "readability": {
            "top_n": null,
            "grouping_column": null,
            "other_bucket": false,
            "label_strategy": "standard"
          },
          "notes": "Summarize profitability posture and key cost drivers at a glance with color-coded indicators when discounts or shipping costs are out of expected bands."
        },
        {
          "id": "profit_by_priority",
          "title": "Profit by Order Priority",
          "lane": "risk",
          "question": "Are certain order priorities systematically less profitable?",
          "chart_type": "bar",
          "served_needs": [
            "Avoid discovering margin erosion only at quarter-end instead of catching it in time to act."
          ],
          "inputs": {
            "x": "Order Priority",
            "y_metrics": [
              "Total Profit"
            ],
            "group_by": null,
            "color_by": "Order Priority",
            "columns": null
          },
          "readability": {
            "top_n": null,
            "grouping_column": "Order Priority",
            "other_bucket": false,
            "label_strategy": "standard"
          },
          "notes": "Compare Total Profit across order priorities; negative bars highlight priorities that may be over-discounted or costly to serve."
        },
        {
          "id": "discount_vs_profit",
          "title": "Discount vs Profit",
          "lane": "driver",
          "question": "How do discount levels correlate with profit?",
          "chart_type": "scatter",
          "served_needs": [
            "Spot margin erosion from discounting, shipping costs, or low-margin products."
          ],
          "inputs": {
            "x": "Discount",
            "y_metrics": [
              "Total Profit"
            ],
            "group_by": "Customer Segment",
            "color_by": "Customer Segment",
            "columns": null
          },
          "readability": {
            "top_n": null,
            "grouping_column": "Customer Segment",
            "other_bucket": false,
            "label_strategy": "standard"
          },
          "notes": "Plot aggregated profit by discount bucket and segment; the Forge can bin Discount values (e.g., 0–5%, 5–10%, etc.) to show where high discounts consistently erode profit."
        },
        {
          "id": "shipping_cost_vs_sales",
          "title": "Shipping Cost vs Sales",
          "lane": "risk",
          "question": "Where do high shipping costs relative to sales threaten profitability?",
          "chart_type": "scatter",
          "served_needs": [
            "Spot margin erosion from discounting, shipping costs, or low-margin products."
          ],
          "inputs": {
            "x": "Shipping Cost",
            "y_metrics": [
              "Total Sales"
            ],
            "group_by": "Ship Mode",
            "color_by": "Ship Mode",
            "columns": null
          },
          "readability": {
            "top_n": null,
            "grouping_column": "Ship Mode",
            "other_bucket": false,
            "label_strategy": "standard"
          },
          "notes": "Highlight rows or buckets where Shipping Cost is high but Sales is relatively low; supports decisions about minimum order sizes or shipping terms."
        },
        {
          "id": "loss_making_orders_table",
          "title": "Loss-Making Orders",
          "lane": "exploration",
          "question": "Which individual orders are losing money, and why?",
          "chart_type": "table",
          "served_needs": [
            "Avoid discovering margin erosion only at quarter-end instead of catching it in time to act.",
            "See which customers and products deserve more sales focus versus de-prioritization."
          ],
          "inputs": {
            "x": null,
            "y_metrics": null,
            "group_by": "Order ID",
            "color_by": null,
            "columns": [
              "Order ID",
              "Order Date",
              "Customer Name",
              "Customer Segment",
              "Product Name",
              "Product Category",
              "Sales",
              "Profit",
              "Discount",
              "Shipping Cost",
              "Order Priority",
              "Ship Mode"
            ]
          },
          "readability": {
            "top_n": 200,
            "grouping_column": "Order ID",
            "other_bucket": false,
            "label_strategy": "truncate_long"
          },
          "notes": "Filter underlying data to Profit < 0 to show only loss-making rows; VP can scan for patterns in discounting, ship modes, and priorities driving losses."
        }
      ]
    },
    {
      "id": "operations_fulfillment",
      "title": "Operational & Fulfillment Performance",
      "purpose": "Help the VP of Sales understand service-level and shipping trade-offs that affect customer experience and profitability.",
      "served_needs": [
        "Track operational performance of shipping and fulfillment.",
        "Know when to escalate fulfillment and shipping issues that hurt profitability or service levels."
      ],
      "filters": [
        "date_range",
        "region",
        "customer_segment",
        "product_category",
        "order_priority",
        "ship_mode"
      ],
      "panels": [
        {
          "id": "operations_kpi_row",
          "title": "Operational KPIs",
          "lane": "health",
          "question": "What is the current level of order volume and shipping cost burden?",
          "chart_type": "kpi_row",
          "served_needs": [
            "Track operational performance of shipping and fulfillment."
          ],
          "inputs": {
            "x": null,
            "y_metrics": [
              "Total Orders",
              "Total Units Sold",
              "Total Shipping Cost",
              "Average Shipping Cost per Order"
            ],
            "group_by": null,
            "color_by": null,
            "columns": null
          },
          "readability": {
            "top_n": null,
            "grouping_column": null,
            "other_bucket": false,
            "label_strategy": "standard"
          },
          "notes": "High-level view of operational load and cost footprint to start the operational conversation."
        },
        {
          "id": "orders_by_ship_mode",
          "title": "Orders by Ship Mode",
          "lane": "distribution",
          "question": "How is order volume distributed across ship modes?",
          "chart_type": "bar",
          "served_needs": [
            "Track operational performance of shipping and fulfillment."
          ],
          "inputs": {
            "x": "Ship Mode",
            "y_metrics": [
              "Total Orders"
            ],
            "group_by": null,
            "color_by": "Ship Mode",
            "columns": null
          },
          "readability": {
            "top_n": null,
            "grouping_column": "Ship Mode",
            "other_bucket": false,
            "label_strategy": "standard"
          },
          "notes": "Show number of orders by ship mode to understand load on each shipping channel."
        },
        {
          "id": "sales_by_ship_mode",
          "title": "Sales by Ship Mode",
          "lane": "driver",
          "question": "Which ship modes are tied to the most revenue?",
          "chart_type": "horizontal_bar",
          "served_needs": [
            "Track operational performance of shipping and fulfillment.",
            "Know when to escalate fulfillment and shipping issues that hurt profitability or service levels."
          ],
          "inputs": {
            "x": "Ship Mode",
            "y_metrics": [
              "Total Sales"
            ],
            "group_by": null,
            "color_by": "Ship Mode",
            "columns": null
          },
          "readability": {
            "top_n": null,
            "grouping_column": "Ship Mode",
            "other_bucket": false,
            "label_strategy": "standard"
          },
          "notes": "Link revenue to ship modes so any service issues in key modes are immediately visible in a sales context."
        },
        {
          "id": "orders_by_priority",
          "title": "Orders by Priority Level",
          "lane": "risk",
          "question": "Is there a heavy mix of high-priority or critical orders that could stress operations?",
          "chart_type": "bar",
          "served_needs": [
            "Know when to escalate fulfillment and shipping issues that hurt profitability or service levels."
          ],
          "inputs": {
            "x": "Order Priority",
            "y_metrics": [
              "Total Orders"
            ],
            "group_by": null,
            "color_by": "Order Priority",
            "columns": null
          },
          "readability": {
            "top_n": null,
            "grouping_column": "Order Priority",
            "other_bucket": false,
            "label_strategy": "standard"
          },
          "notes": "Show the count of orders by priority; spikes in Critical or High may indicate upcoming strain on logistics and service levels."
        },
        {
          "id": "shipping_cost_by_region",
          "title": "Shipping Cost by Region",
          "lane": "driver",
          "question": "Which regions are most expensive to serve from a shipping perspective?",
          "chart_type": "horizontal_bar",
          "served_needs": [
            "Track operational performance of shipping and fulfillment."
          ],
          "inputs": {
            "x": "Region",
            "y_metrics": [
              "Total Shipping Cost"
            ],
            "group_by": null,
            "color_by": "Region",
            "columns": null
          },
          "readability": {
            "top_n": null,
            "grouping_column": "Region",
            "other_bucket": false,
            "label_strategy": "standard"
          },
          "notes": "Compare Total Shipping Cost by region to identify territories that may need pricing or logistics review."
        }
      ]
    },
    {
      "id": "order_explorer",
      "title": "Order Explorer",
      "purpose": "Provide a flexible, detailed view of individual orders for ad-hoc investigation and answering one-off questions.",
      "served_needs": [
        "Quickly drill into specific orders and customers when questions come up.",
        "Avoid missing patterns in unprofitable orders because the underlying data is too granular and messy."
      ],
      "filters": [
        "date_range",
        "customer_segment",
        "region",
        "product_category",
        "order_priority",
        "ship_mode"
      ],
      "panels": [
        {
          "id": "orders_detail_table",
          "title": "All Orders Detail",
          "lane": "exploration",
          "question": "What are the detailed attributes of each order in the filtered set?",
          "chart_type": "table",
          "served_needs": [
            "Quickly drill into specific orders and customers when questions come up."
          ],
          "inputs": {
            "x": null,
            "y_metrics": null,
            "group_by": null,
            "color_by": null,
            "columns": [
              "Order ID",
              "Row ID",
              "Order Date",
              "Ship Date",
              "Customer Name",
              "Customer Segment",
              "Region",
              "Province",
              "Product Category",
              "Product Sub-Category",
              "Product Name",
              "Order Quantity",
              "Unit Price",
              "Sales",
              "Discount",
              "Profit",
              "Shipping Cost",
              "Order Priority",
              "Ship Mode",
              "Product Container",
              "Product Base Margin"
            ]
          },
          "readability": {
            "top_n": 1000,
            "grouping_column": null,
            "other_bucket": false,
            "label_strategy": "truncate_long"
          },
          "notes": "Primary detail grid for row-level exploration; support sorting and column-level search if possible."
        },
        {
          "id": "orders_over_time",
          "title": "Order Count Over Time",
          "lane": "health",
          "question": "How many orders are being placed over time in the filtered view?",
          "chart_type": "line",
          "served_needs": [
            "Monitor top-line sales, profit, and order volume over time."
          ],
          "inputs": {
            "x": "Order Date",
            "y_metrics": [
              "Total Orders"
            ],
            "group_by": null,
            "color_by": null,
            "columns": null
          },
          "readability": {
            "top_n": null,
            "grouping_column": "Order Date",
            "other_bucket": false,
            "label_strategy": "time_compact"
          },
          "notes": "Useful as a cross-check when drilling into the Orders Detail table to contextualize the density of orders in time."
        },
        {
          "id": "orders_by_segment_category",
          "title": "Orders by Segment and Category",
          "lane": "distribution",
          "question": "How are orders distributed across customer segments and product categories?",
          "chart_type": "heatmap",
          "served_needs": [
            "Understand which customer segments, regions, and product categories drive revenue and profit."
          ],
          "inputs": {
            "x": "Customer Segment",
            "y_metrics": [
              "Total Orders"
            ],
            "group_by": "Product Category",
            "color_by": "Product Category",
            "columns": null
          },
          "readability": {
            "top_n": null,
            "grouping_column": "Customer Segment",
            "other_bucket": false,
            "label_strategy": "standard"
          },
          "notes": "Highlights where the bulk of order activity is concentrated across segment-category combinations and can be used to drive targeted follow-up in the detail table."
        }
      ]
    }
  ],
  "constraints": {
    "theme": {
      "mode": "dark",
      "primary_color": "#E01E5A",
      "accent_color": "#0C0C0C",
      "notes": "Shatter theme: cold rupture with deep black base, neon red primary, subtle blue-gray highlight, and light text."
    },
    "accessibility": {
      "colorblind_safe_preferred": true,
      "min_font_size": 12
    },
    "performance": {
      "max_rows_per_chart": 5000,
      "max_rows_per_table": 2000,
      "sampling_ok": true
    },
    "currency_policy": {
      "assume_single_currency_if_unspecified": true,
      "avoid_cross_currency_sums_without_fx": true,
      "notes": "If additional currencies appear in the dataset later, introduce a Currency column and group or filter by it instead of aggregating across currencies without FX data."
    }
  },
  "rationale": "This cockpit is designed for a VP of Sales who needs a fast, reliable view of both revenue growth and profitability quality. The overview tab answers the daily question of whether sales, profit, and volume are on track, while the customer and product views show who and what is actually driving results. The profitability and risk view focuses on discounting, shipping costs, and product economics, directly addressing the fear of hidden margin erosion that only surfaces at quarter-end. Operational and order-level explorer views tie sales performance to fulfillment realities and provide detailed receipts for investigation, ensuring the VP can move smoothly from top-line KPIs to the exact orders and customers that need attention."
}
"""

BLUEPRINT = json.loads(BLUEPRINT_JSON)


def load_dataframe(path: str) -> pd.DataFrame:
    if not os.path.exists(path):
        st.error(f"Data file not found at DATA_PATH ('{path}')")
        return pd.DataFrame()

    encodings = ["utf-8", "cp1252", "latin-1"]
    last_error = None
    for enc in encodings:
        try:
            return pd.read_csv(path, encoding=enc)
        except UnicodeDecodeError as e:
            last_error = e
            continue
        except Exception as e:
            last_error = e
            break
    st.error(f"Could not read data file '{path}' with common encodings. Last error: {last_error}")
    return pd.DataFrame()


def _get_column_spec(blueprint: dict) -> dict:
    dataset = blueprint.get("dataset", {})
    cols = dataset.get("columns", [])
    spec_map = {}
    for c in cols:
        name = c.get("name")
        if isinstance(name, str):
            spec_map[name.strip()] = c
    return spec_map


def _coerce_numeric_series(series: pd.Series) -> pd.Series:
    if series.dtype.kind in "biufc":
        return series
    s = series.astype(str)
    for sym in ["$", "€", "£", "¥"]:
        s = s.str.replace(sym, "", regex=False)
    s = s.str.replace(",", "", regex=False)
    s = s.str.replace(" ", "", regex=False)
    return pd.to_numeric(s, errors="coerce")


def _coerce_datetime_series(series: pd.Series) -> pd.Series:
    if pd.api.types.is_datetime64_any_dtype(series):
        return series
    return pd.to_datetime(series, errors="coerce")


def _coerce_boolean_series(series: pd.Series) -> pd.Series:
    if series.dtype == bool:
        return series
    s = series.astype(str).str.strip().str.lower()
    true_vals = {"true", "yes", "y", "1"}
    false_vals = {"false", "no", "n", "0"}
    mask_true = s.isin(true_vals)
    mask_false = s.isin(false_vals)
    if (mask_true | mask_false).mean() < 0.7:
        return series
    result = pd.Series(index=series.index, dtype="boolean")
    result[mask_true] = True
    result[mask_false] = False
    return result


def prepare_dataframe(df: pd.DataFrame, blueprint: dict) -> pd.DataFrame:
    if df is None:
        return pd.DataFrame()
    df = df.copy()
    df.columns = [c.strip() if isinstance(c, str) else c for c in df.columns]

    col_specs = _get_column_spec(blueprint)

    for col in df.columns:
        spec = col_specs.get(col, {})
        type_guess = spec.get("type_guess")
        col_lower = str(col).lower()

        if type_guess == "datetime" or "date" in col_lower:
            coerced = _coerce_datetime_series(df[col])
            if coerced.notna().sum() > 0:
                df[col] = coerced
                continue

        if type_guess in {"numeric", "currency"}:
            coerced = _coerce_numeric_series(df[col])
            if coerced.notna().sum() > 0:
                df[col] = coerced
                continue

        if df[col].dtype == object:
            sample = df[col].dropna().astype(str).head(50)
            if not sample.empty:
                numeric_trial = pd.to_numeric(
                    sample.str.replace(",", "", regex=False)
                    .str.replace("$", "", regex=False)
                    .str.replace("€", "", regex=False)
                    .str.replace("£", "", regex=False)
                    .str.replace("¥", "", regex=False),
                    errors="coerce",
                )
                if numeric_trial.notna().mean() > 0.8:
                    df[col] = _coerce_numeric_series(df[col])
                    continue

        if type_guess == "boolean":
            df[col] = _coerce_boolean_series(df[col])
            continue

    return df


def apply_filters(df: pd.DataFrame, blueprint: dict) -> tuple[pd.DataFrame, dict]:
    filters = blueprint.get("filters", [])
    if not filters or df.empty:
        return df, {}

    filter_state: dict = {}
    df_filtered = df.copy()

    with st.sidebar:
        st.header("Filters")

        for f in filters:
            f_id = f.get("id")
            label = f.get("label", f_id)
            col_name = f.get("column")
            f_type = f.get("type")
            if not f_id or not col_name:
                continue

            col_name = col_name.strip()
            if col_name not in df_filtered.columns:
                st.warning(f"Filter column '{col_name}' not found in data.")
                filter_state[f_id] = None
                continue

            col_series = df_filtered[col_name]

            if f_type == "date_range":
                col_series = _coerce_datetime_series(col_series)
                df_filtered[col_name] = col_series
                non_null = col_series.dropna()
                if non_null.empty:
                    st.warning(f"No valid dates in column '{col_name}' for date range filter.")
                    filter_state[f_id] = None
                    continue
                min_date = non_null.min().date()
                max_date = non_null.max().date()
                default_value = (min_date, max_date)
                selected = st.date_input(label, value=default_value, key=f_id)
                if isinstance(selected, tuple) and len(selected) == 2:
                    start, end = selected
                else:
                    start = min_date
                    end = max_date
                filter_state[f_id] = (start, end)
                mask = col_series.dt.date.between(start, end)
                df_filtered = df_filtered[mask]
            elif f_type == "select":
                unique_vals = sorted([v for v in col_series.dropna().unique().tolist()])
                options = ["All"] + unique_vals
                selected = st.selectbox(label, options=options, index=0, key=f_id)
                filter_state[f_id] = selected
                if selected != "All":
                    df_filtered = df_filtered[df_filtered[col_name] == selected]
            elif f_type == "multi_select":
                unique_vals = sorted([v for v in col_series.dropna().unique().tolist()])
                selected = st.multiselect(label, options=unique_vals, default=unique_vals, key=f_id)
                filter_state[f_id] = selected
                if selected:
                    df_filtered = df_filtered[df_filtered[col_name].isin(selected)]
            elif f_type == "slider":
                numeric_col = _coerce_numeric_series(col_series)
                df_filtered[col_name] = numeric_col
                non_null = numeric_col.dropna()
                if non_null.empty:
                    st.warning(f"No numeric data for slider filter on '{col_name}'.")
                    filter_state[f_id] = None
                    continue
                min_val = float(non_null.min())
                max_val = float(non_null.max())
                selected = st.slider(label, min_val, max_val, (min_val, max_val), key=f_id)
                filter_state[f_id] = selected
                low, high = selected
                df_filtered = df_filtered[(numeric_col >= low) & (numeric_col <= high)]
            elif f_type == "checkbox":
                checked = st.checkbox(label, value=False, key=f_id)
                filter_state[f_id] = checked
                if checked:
                    series = df_filtered[col_name]
                    if series.dtype == bool or str(series.dtype) == "boolean":
                        df_filtered = df_filtered[series]
                    elif pd.api.types.is_numeric_dtype(series):
                        df_filtered = df_filtered[series > 0]

    return df_filtered, filter_state


def compute_metric(df: pd.DataFrame, metric_name: str, group_by=None):
    metrics_spec = BLUEPRINT.get("metrics", {})
    spec = metrics_spec.get(metric_name)
    if spec is None or df is None or df.empty:
        return None

    source_column = spec.get("source_column")
    if source_column not in df.columns:
        return None

    df_metric = df.copy()

    metric_filter = spec.get("filter")
    if isinstance(metric_filter, dict):
        col = metric_filter.get("column")
        op = metric_filter.get("operator")
        val = metric_filter.get("value")
        if col in df_metric.columns and op in {"==", "!=", ">", "<", ">=", "<="}:
            try:
                if op == "==":
                    df_metric = df_metric[df_metric[col] == val]
                elif op == "!=":
                    df_metric = df_metric[df_metric[col] != val]
                elif op == ">":
                    df_metric = df_metric[df_metric[col] > val]
                elif op == "<":
                    df_metric = df_metric[df_metric[col] < val]
                elif op == ">=":
                    df_metric = df_metric[df_metric[col] >= val]
                elif op == "<=":
                    df_metric = df_metric[df_metric[col] <= val]
            except Exception:
                pass

    agg = spec.get("aggregation", "sum")
    valid_aggs = {"sum", "mean", "count", "count_distinct", "min", "max"}
    if agg not in valid_aggs:
        agg = "sum"

    if group_by is None:
        series = df_metric[source_column]
        if agg == "sum":
            value = series.sum()
        elif agg == "mean":
            value = series.mean()
        elif agg == "count":
            value = series.count()
        elif agg == "count_distinct":
            value = series.nunique(dropna=True)
        elif agg == "min":
            value = series.min()
        elif agg == "max":
            value = series.max()
        else:
            value = series.sum()

        if pd.isna(value):
            return None
        if hasattr(value, "item"):
            try:
                value = value.item()
            except Exception:
                pass
        return value
    else:
        if isinstance(group_by, str):
            group_cols = [group_by]
        else:
            group_cols = list(group_by)

        if not group_cols:
            return None

        group_obj = df_metric.groupby(group_cols, dropna=False)[source_column]
        if agg == "sum":
            result = group_obj.sum()
        elif agg == "mean":
            result = group_obj.mean()
        elif agg == "count":
            result = group_obj.count()
        elif agg == "count_distinct":
            result = group_obj.nunique(dropna=True)
        elif agg == "min":
            result = group_obj.min()
        elif agg == "max":
            result = group_obj.max()
        else:
            result = group_obj.sum()

        result_df = result.reset_index(name=metric_name)
        return result_df


def _format_metric_value(metric_name: str, value):
    spec = BLUEPRINT.get("metrics", {}).get(metric_name, {})
    fmt = spec.get("format", "integer")
    if value is None:
        return "N/A"
    try:
        if fmt.startswith("currency"):
            return f"{value:,.2f}"
        if fmt == "percent":
            return f"{value:.1%}" if abs(value) <= 1 else f"{value:.1f}%"
        if fmt == "integer":
            return f"{int(round(value)):,}"
        return f"{value:,.2f}"
    except Exception:
        return str(value)


def _apply_shatter_theme_to_fig(fig, blueprint: dict):
    constraints = blueprint.get("constraints", {})
    theme = constraints.get("theme", {})
    accessibility = constraints.get("accessibility", {})
    base_color = theme.get("accent_color", "#0C0C0C")
    text_color = "#E3E3E3"
    grid_color = "#222222"
    min_font_size = accessibility.get("min_font_size", 12)

    fig.update_layout(
        template="plotly_dark",
        plot_bgcolor=base_color,
        paper_bgcolor=base_color,
        font=dict(color=text_color, size=max(12, min_font_size)),
        xaxis=dict(
            gridcolor=grid_color,
            zerolinecolor=grid_color,
            linecolor=grid_color
        ),
        yaxis=dict(
            gridcolor=grid_color,
            zerolinecolor=grid_color,
            linecolor=grid_color
        ),
        legend=dict(
            bgcolor="rgba(0,0,0,0)",
            font=dict(color=text_color)
        )
    )
    # NOTE: Do NOT touch trace colors; let Plotly's defaults show category differences.
    return fig


def render_panel(df: pd.DataFrame, view: dict, panel: dict, filter_state: dict):
    try:
        title = panel.get("title", panel.get("id", "Panel"))
        question = panel.get("question", "")
        chart_type = panel.get("chart_type", "table")
        inputs = panel.get("inputs", {}) or {}
        readability = panel.get("readability", {}) or {}

        st.subheader(title)
        if question:
            st.caption(question)

        if df is None or df.empty:
            st.info("No data available for this panel with the current filters.")
            return

        perf = BLUEPRINT.get("constraints", {}).get("performance", {})
        max_rows_chart = perf.get("max_rows_per_chart")
        max_rows_table = perf.get("max_rows_per_table")

        x_col = inputs.get("x")
        y_metrics = inputs.get("y_metrics") or []
        group_by = inputs.get("group_by")
        color_by = inputs.get("color_by")
        table_columns = inputs.get("columns")

        if chart_type == "kpi_row":
            if not y_metrics:
                st.warning("No metrics defined for KPI row.")
                return
            cols = st.columns(len(y_metrics))
            for idx, metric_name in enumerate(y_metrics):
                val = compute_metric(df, metric_name, group_by=None)
                label = metric_name
                display_val = _format_metric_value(metric_name, val)
                with cols[idx]:
                    st.metric(label=label, value=display_val)
            return

        if chart_type == "table":
            if not table_columns:
                st.warning("No columns defined for table.")
                return

            group_cols = None
            if group_by is not None:
                group_cols = [group_by] if isinstance(group_by, str) else list(group_by)

            metrics_spec = BLUEPRINT.get("metrics", {})
            df_table = None

            if group_cols:
                for gc in group_cols:
                    if gc not in df.columns:
                        st.warning(f"Group-by column '{gc}' not found in data for table.")
                        return
                df_group = df[group_cols].drop_duplicates().reset_index(drop=True)

                for col in table_columns:
                    if col in group_cols:
                        continue
                    if col in metrics_spec:
                        continue
                    if col in df.columns:
                        attr = df.groupby(group_cols, dropna=False)[col].first().reset_index()
                        df_group = df_group.merge(attr, on=group_cols, how="left")

                for col in table_columns:
                    if col in metrics_spec:
                        metric_df = compute_metric(df, col, group_by=group_cols)
                        if isinstance(metric_df, pd.DataFrame) and not metric_df.empty:
                            df_group = df_group.merge(metric_df, on=group_cols, how="left")

                df_table = df_group
            else:
                existing_cols = [c for c in table_columns if c in df.columns]
                if not existing_cols:
                    st.warning("None of the specified table columns are present in the data.")
                    return
                df_table = df[existing_cols].copy()

            ordered_cols = [c for c in table_columns if c in df_table.columns]
            remaining = [c for c in df_table.columns if c not in ordered_cols]
            df_table = df_table[ordered_cols + remaining]

            top_n = readability.get("top_n")
            if top_n is not None and isinstance(top_n, int) and top_n > 0:
                sort_col = None
                for m in table_columns:
                    if m in df_table.columns and pd.api.types.is_numeric_dtype(df_table[m]):
                        sort_col = m
                        break
                if sort_col:
                    df_table = df_table.sort_values(by=sort_col, ascending=False)
                df_table = df_table.head(top_n)

            if max_rows_table is not None and isinstance(max_rows_table, int):
                if len(df_table) > max_rows_table:
                    df_table = df_table.head(max_rows_table)
                    st.caption(f"Showing first {max_rows_table} rows (truncated for performance).")

            st.dataframe(df_table)
            return

        group_cols = []
        if x_col:
            group_cols.append(x_col)
        if group_by:
            if isinstance(group_by, list):
                group_cols.extend(group_by)
            else:
                group_cols.append(group_by)
        if not group_cols:
            group_cols = None

        df_agg = None
        for metric_name in y_metrics:
            metric_df = compute_metric(df, metric_name, group_by=group_cols)
            if isinstance(metric_df, pd.DataFrame) and not metric_df.empty:
                if df_agg is None:
                    df_agg = metric_df
                else:
                    merge_cols = [c for c in df_agg.columns if c in metric_df.columns]
                    if not merge_cols:
                        merge_cols = group_cols or []
                    df_agg = pd.merge(df_agg, metric_df, on=merge_cols, how="outer")

        if df_agg is None or df_agg.empty:
            st.info("No aggregated data available for this panel.")
            return

        top_n = readability.get("top_n")
        if top_n is not None and isinstance(top_n, int) and top_n > 0:
            sort_col = None
            for m in y_metrics:
                if m in df_agg.columns and pd.api.types.is_numeric_dtype(df_agg[m]):
                    sort_col = m
                    break
            if sort_col:
                df_agg = df_agg.sort_values(by=sort_col, ascending=False).head(top_n)

        truncated_msg = None
        if chart_type != "table" and max_rows_chart is not None and isinstance(max_rows_chart, int):
            if len(df_agg) > max_rows_chart:
                df_agg = df_agg.head(max_rows_chart)
                truncated_msg = f"Showing first {max_rows_chart} rows (truncated for performance)."

        fig = None
        chart_key = f"{view.get('id','view')}__{panel.get('id','panel')}__{chart_type}"

        color_arg = None
        if color_by and color_by in df_agg.columns:
            color_arg = color_by

        if chart_type in {"line", "area"}:
            if not x_col or x_col not in df_agg.columns:
                st.warning("X-axis column not available for line/area chart.")
                return
            value_vars = [m for m in y_metrics if m in df_agg.columns]
            if not value_vars:
                st.warning("No metrics available for line/area chart.")
                return
            if len(value_vars) == 1:
                metric_col = value_vars[0]
                if chart_type == "line":
                    fig = px.line(df_agg, x=x_col, y=metric_col, color=color_arg)
                else:
                    fig = px.area(df_agg, x=x_col, y=metric_col, color=color_arg)
            else:
                id_vars = [c for c in df_agg.columns if c not in value_vars]
                df_melt = df_agg.melt(id_vars=id_vars, value_vars=value_vars, var_name="Metric", value_name="Value")
                if chart_type == "line":
                    fig = px.line(df_melt, x=x_col, y="Value", color="Metric")
                else:
                    fig = px.area(df_melt, x=x_col, y="Value", color="Metric")
        elif chart_type in {"bar", "horizontal_bar"}:
            value_vars = [m for m in y_metrics if m in df_agg.columns]
            if not value_vars:
                st.warning("No metrics available for bar chart.")
                return
            metric_col = value_vars[0]
            if chart_type == "horizontal_bar":
                if not x_col or x_col not in df_agg.columns:
                    st.warning("X-axis (category) column not available for horizontal bar chart.")
                    return
                fig = px.bar(df_agg, x=metric_col, y=x_col, color=color_arg, orientation="h")
            else:
                if not x_col or x_col not in df_agg.columns:
                    st.warning("X-axis column not available for bar chart.")
                    return
                fig = px.bar(df_agg, x=x_col, y=metric_col, color=color_arg)
        elif chart_type == "scatter":
            value_vars = [m for m in y_metrics if m in df_agg.columns]
            if not x_col or x_col not in df_agg.columns or not value_vars:
                st.warning("X-axis or metric column not available for scatter chart.")
                return
            metric_col = value_vars[0]
            fig = px.scatter(df_agg, x=x_col, y=metric_col, color=color_arg)
        elif chart_type == "donut":
            value_vars = [m for m in y_metrics if m in df_agg.columns]
            if not x_col or x_col not in df_agg.columns or not value_vars:
                st.warning("X-axis or metric column not available for donut chart.")
                return
            metric_col = value_vars[0]
            fig = px.pie(df_agg, names=x_col, values=metric_col, hole=0.4)
        elif chart_type == "heatmap":
            value_vars = [m for m in y_metrics if m in df_agg.columns]
            if not x_col or not group_by or not value_vars:
                st.warning("Heatmap requires x, group_by, and at least one metric.")
                return
            metric_col = value_vars[0]
            row_dim = group_by[0] if isinstance(group_by, list) else group_by
            if row_dim not in df_agg.columns or x_col not in df_agg.columns:
                st.warning("Heatmap dimensions not available in aggregated data.")
                return
            pivot = df_agg.pivot(index=row_dim, columns=x_col, values=metric_col)
            fig = px.imshow(pivot, aspect="auto")
        else:
            st.warning(f"Unknown chart type '{chart_type}'.")
            return

        if fig is not None:
            fig = _apply_shatter_theme_to_fig(fig, BLUEPRINT)
            st.plotly_chart(fig, use_container_width=True, key=chart_key)
            if truncated_msg:
                st.caption(truncated_msg)
    except Exception:
        st.warning(f"Could not render panel '{panel.get('title', panel.get('id', 'panel'))}' due to an internal error.")
        return


def render_views(df: pd.DataFrame, blueprint: dict, filter_state: dict):
    views = blueprint.get("views", [])
    if not views:
        st.warning("No views defined in blueprint.")
        return

    tab_titles = [v.get("title", v.get("id", "View")) for v in views]
    tabs = st.tabs(tab_titles)

    for tab, view in zip(tabs, views):
        with tab:
            view_title = view.get("title", view.get("id", "View"))
            purpose = view.get("purpose", "")
            st.title(view_title)
            if purpose:
                st.caption(purpose)

            if df is None or df.empty:
                st.info("No data matches the current filters.")
            panels = view.get("panels", [])
            for panel in panels:
                render_panel(df, view, panel, filter_state)


def _inject_shatter_global_css(blueprint: dict):
    constraints = blueprint.get("constraints", {})
    theme = constraints.get("theme", {})
    accessibility = constraints.get("accessibility", {})
    base = theme.get("accent_color", "#0C0C0C")
    primary = theme.get("primary_color", "#E01E5A")
    highlight = "#A7BBC7"
    text = "#E3E3E3"
    min_font_size = accessibility.get("min_font_size", 12)

    css = f"""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@400;500;600;700&family=IBM+Plex+Mono:wght@400;500;600&display=swap');

    .stApp {{
        background-color: {base};
        color: {text};
        font-family: 'Space Grotesk', system-ui, -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
    }}
    .block-container {{
        padding-top: 3.5rem;
        color: {text};
        font-size: {max(12, min_font_size)}px;
    }}
    [data-testid="stSidebar"] > div:first-child {{
        background: radial-gradient(circle at top left, #151515 0, {base} 55%);
        color: {text};
        border-right: 1px solid rgba(255,255,255,0.04);
        box-shadow: 0 0 40px rgba(0,0,0,0.8);
    }}
    [data-testid="stSidebar"] h1, 
    [data-testid="stSidebar"] h2, 
    [data-testid="stSidebar"] h3 {{
        color: {primary};
        letter-spacing: 0.06em;
        text-transform: uppercase;
        font-size: 0.9rem;
    }}
    h1, h2, h3, h4, h5, h6 {{
        color: {primary};
        letter-spacing: 0.04em;
        text-transform: uppercase;
        font-family: 'Space Grotesk', system-ui, sans-serif;
    }}
    a {{
        color: {highlight};
    }}
    a:hover {{
        text-shadow: 0 0 8px rgba(167,187,199,0.7);
    }}
    .stMetric > div {{
        border-radius: 0.8rem;
        border: 1px solid rgba(167,187,199,0.32);
        padding: 0.6rem 0.9rem;
        background: linear-gradient(135deg, rgba(224,30,90,0.08), rgba(12,12,12,0.95));
        box-shadow: 0 0 0 rgba(224,30,90,0.0);
        transition: box-shadow 200ms ease-out, transform 200ms ease-out, border-color 200ms ease-out;
        font-family: 'IBM Plex Mono', ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, 'Liberation Mono', 'Courier New', monospace;
    }}
    .stMetric > div:hover {{
        box-shadow: 0 0 24px rgba(224,30,90,0.55);
        border-color: rgba(224,30,90,0.75);
        transform: translateY(-1px);
    }}
    .stMetric > div > div:nth-child(1) {{
        color: {highlight};
        font-weight: 600;
        text-transform: uppercase;
        font-size: 0.7rem;
        letter-spacing: 0.12em;
    }}
    .stMetric > div > div:nth-child(2) {{
        color: {text};
        font-weight: 600;
        font-size: 1.4rem;
    }}
    .stTabs [data-baseweb="tab-list"] {{
        gap: 0.5rem;
        margin-top: 0.75rem;
        border-bottom: 1px solid rgba(227,227,227,0.06);
    }}
    .stTabs [data-baseweb="tab"] {{
        background-color: #111111;
        color: {text};
        border-radius: 999px;
        padding: 0.25rem 0.9rem;
        border: 1px solid rgba(167,187,199,0.45);
        font-family: 'IBM Plex Mono', ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, 'Liberation Mono', 'Courier New', monospace;
        font-size: 0.75rem;
        text-transform: uppercase;
        letter-spacing: 0.12em;
        transition: box-shadow 200ms ease-out, border-color 200ms ease-out, background 200ms ease-out, transform 120ms ease-out;
        box-shadow: 0 0 0 rgba(224,30,90,0.0);
    }}
    .stTabs [data-baseweb="tab"]:hover {{
        box-shadow: 0 0 16px rgba(224,30,90,0.55);
        border-color: {primary};
        transform: translateY(-0.5px);
    }}
    .stTabs [aria-selected="true"] {{
        background: radial-gradient(circle at top, {primary} 0, #3c0a20 60%);
        color: #FFFFFF !important;
        border-color: {primary} !important;
        box-shadow: 0 0 24px rgba(224,30,90,0.85) !important;
    }}
    /* subtle shimmer edge on containers */
    .stCard, .stDataFrame, .element-container > div {{
        border-radius: 0.9rem;
        border: 1px solid rgba(167,187,199,0.18);
        backdrop-filter: blur(6px);
    }}
    </style>
    """
    st.markdown(css, unsafe_allow_html=True)


def main():
    page_title = BLUEPRINT.get("meta", {}).get("role_narrative", "Frame & Forge Dashboard")
    st.set_page_config(page_title=page_title, layout="wide")

    _inject_shatter_global_css(BLUEPRINT)

    st.sidebar.title("Frame & Forge")
    st.sidebar.caption("Interactive dashboard generated from blueprint.")

    df = load_dataframe(DATA_PATH)
    if df.empty:
        st.stop()

    df_prepared = prepare_dataframe(df, BLUEPRINT)
    df_filtered, filter_state = apply_filters(df_prepared, BLUEPRINT)

    render_views(df_filtered, BLUEPRINT, filter_state)


if __name__ == "__main__":
    main()
