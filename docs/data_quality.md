# Data Quality Report

## 1. Overview

### 1.1 Data Source

The data used for this project is obtained from a Supabase PostgreSQL database. The source data is stored in the `shop` schema.

Seven source tables were identified and inspected:

| Table | Record Count |
|---|---:|
| addresses | 465 |
| categories | 8 |
| customers | 310 |
| order_items | 3,651 |
| orders | 1,500 |
| payments | 1,583 |
| products | 48 |
| **Total** | **7,565** |

### 1.2 Purpose of the Assessment

The assessment was conducted to understand the condition and reliability of the source data before extraction, transformation and loading into the data warehouse.

The investigation covered:

- Missing values.
- Duplicate identifiers.
- Referential integrity.
- Inconsistent categorical values.
- Invalid numeric values.
- Reconciliation of order totals against order-item calculations.
- Comparison of order totals with payment records.

All inspections were performed using read-only queries against the source database.

## 2. Missing Values

The inspection identified missing values in six columns across four tables.

| Table | Column | Missing Records |
|---|---|---:|
| addresses | postal_code | 465 |
| customers | email | 15 |
| customers | phone | 12 |
| payments | transaction_ref | 85 |
| payments | paid_at | 302 |
| products | cost_price | 5 |

### 2.1 Observations

- All 465 address records have missing postal codes.
- Some customers do not have email addresses or phone numbers.
- Some payment records have missing transaction references and payment dates. These may be associated with payment attempts that were unsuccessful or not completed.
- Five products have no recorded cost price. This may limit the accuracy of product-level profit and margin calculations.

Missing values should not automatically be treated as errors. Their handling will depend on the business meaning of each field and the requirements of downstream analysis.

## 3. Categorical Data Inspection

Distinct values were examined in selected categorical columns.

### 3.1 Order Status

| Source Value | Record Count |
|---|---:|
| cancelled | 118 |
| COMPLETE | 68 |
| completed | 822 |
| Completed | 69 |
| pending | 85 |
| processing | 126 |
| refunded | 59 |
| shipped | 153 |

The values `COMPLETE`, `Completed` and `completed` appear to represent the same status but use inconsistent capitalisation or spelling.

This inconsistency should be addressed during transformation to ensure that equivalent statuses are grouped consistently in analytical queries.

### 3.2 Other Categorical Columns

The following distinct values were identified:

**Payment methods**
- bank_transfer
- card
- pay_on_delivery
- ussd
- wallet

**Payment statuses**
- failed
- pending
- refunded
- successful

**Address types**
- billing
- shipping

**Customer activity**
- True: 298
- False: 12

**Product activity**
- True: 48

No obvious inconsistencies were identified in these other inspected categorical values.

## 4. Duplicate Identifier Inspection

The primary identifier column in each of the seven source tables was inspected for duplicate values.

| Table | Identifier Column | Duplicate Records |
|---|---|---:|
| addresses | address_id | 0 |
| categories | category_id | 0 |
| customers | customer_id | 0 |
| order_items | order_item_id | 0 |
| orders | order_id | 0 |
| payments | payment_id | 0 |
| products | product_id | 0 |

No duplicate identifier values were found in any of the inspected tables.

This indicates that the inspected identifiers are unique within their respective tables. However, this check does not independently establish that every identifier is non-null.

## 5. Referential Integrity Inspection

Although no declared database constraints were found in the source schema, the logical relationships between the tables were tested using SQL queries.

The following relationships were inspected:

| Child Table | Foreign Key Column | Parent Table | Parent Key | Orphan Records |
|---|---|---|---|---:|
| addresses | customer_id | customers | customer_id | 0 |
| orders | customer_id | customers | customer_id | 0 |
| orders | shipping_address_id | addresses | address_id | 0 |
| products | category_id | categories | category_id | 0 |
| order_items | order_id | orders | order_id | 0 |
| order_items | product_id | products | product_id | 0 |
| payments | order_id | orders | order_id | 0 |

No orphan records were found in the inspected relationships.

The `shipping_address_id` column in the orders table allows missing values. Only non-null values were checked against the addresses table.

These findings indicate that the current source records respect the inspected logical relationships, even though corresponding foreign key constraints are not declared in the source database.

## 6. Numeric Data Quality Inspection

The following numeric columns were inspected for invalid values:

| Table | Column | Validation Check | Invalid Records |
|---|---|---|---:|
| order_items | quantity | Zero or negative quantities | 5 |
| order_items | unit_price | Negative prices | 0 |
| order_items | discount_pct | Values outside 0-100% | 0 |
| products | unit_price | Negative prices | 0 |
| products | cost_price | Negative costs | 0 |
| orders | total_amount | Negative order totals | 1 |
| payments | amount | Negative payment amounts | 0 |

### 6.1 Negative Quantities

Five order-item records were found with a quantity of -1.

The affected order IDs are:

- 300
- 600
- 900
- 1200
- 1500

Further inspection showed that these records occur in orders with different statuses. Some of the affected orders also contain positive-quantity items.

The available source information does not establish whether these negative quantities represent returns, adjustments or data-entry errors. They should therefore be preserved and flagged for investigation rather than automatically removed or converted to positive values.

### 6.2 Negative Order Total

One order was found with a negative recorded total:

- Order ID: 300
- Order status: completed
- Recorded total: -NGN 5,500
- Number of payment records: 0

This order also contains an order item with a quantity of -1 and a line value of -NGN 5,500.

This is an unusual combination that requires attention during downstream analysis.

## 7. Order Total Reconciliation

The recorded total in the orders table was compared with the calculated total of its associated order items.

The calculated item total used the following formula:

`quantity * unit_price * (1 - discount_pct / 100)`

The reconciliation identified seven orders with differences greater than NGN 0.01.

| Order ID | Order Status | Recorded Total (NGN) | Calculated Item Total (NGN) | Difference (NGN) |
|---:|---|---:|---:|---:|
| 200 | completed | 51,750 | 50,250 | 1,500 |
| 400 | refunded | 20,500 | 19,000 | 1,500 |
| 600 | completed | 14,630 | 13,130 | 1,500 |
| 800 | cancelled | 70,975 | 69,475 | 1,500 |
| 1000 | completed | 75,000 | 73,500 | 1,500 |
| 1200 | completed | 21,525 | 20,025 | 1,500 |
| 1400 | shipped | 66,000 | 64,500 | 1,500 |

### 7.1 Observations

- All seven affected orders have a difference of exactly NGN 1,500.
- The affected orders have different shipping address IDs and different numbers of order items.
- The available evidence does not confirm the reason for the recurring difference. An additional order-level charge is one possible explanation, but this has not been established.
- Payment records generally match the recorded order totals rather than the calculated item totals.

### 7.2 Payment Record Observations

Further inspection of the seven affected orders identified the following:

- Orders 600 and 1200 each have two payment attempts: one successful and one failed.
- Order 400 has a refunded payment.
- Order 800 has a failed payment despite being marked as cancelled.
- Order 1400 has a successful payment of NGN 65,500, which is NGN 500 less than its recorded order total of NGN 66,000.
- The other inspected payment records match their respective recorded order totals.

These findings demonstrate that an order can have multiple payment records and that payment status must be considered when analysing financial transactions.

Payment records should be treated at payment-attempt level. They should not be joined directly to individual order items before aggregation, as this can duplicate order-item values and inflate calculated totals.

## 8. Overall Data Quality Assessment

The source database contains 7,565 records across seven tables. The inspections show that the data is generally structured and that the tested identifiers and logical table relationships are consistent.

However, several issues require attention during data transformation and analysis.

### 8.1 Key Findings

| Area | Finding | Assessment |
|---|---|---|
| Missing values | Missing postal codes, customer contact details, payment references, payment dates and product costs | Requires appropriate handling |
| Categorical consistency | Three variations of the completed order status | Standardisation required |
| Duplicate identifiers | No duplicate identifiers found | Passed |
| Referential integrity | No orphan records found in tested relationships | Passed |
| Numeric values | Five negative quantities and one negative order total | Requires investigation |
| Order reconciliation | Seven orders have a consistent NGN 1,500 difference | Requires investigation |
| Payment records | Multiple payment attempts exist for some orders | Careful aggregation required |

### 8.2 Recommendations for Data Transformation

The following measures are recommended for the data pipeline:

1. Standardise order status values so that equivalent categories are represented consistently.
2. Preserve missing values where they are meaningful, rather than replacing them indiscriminately.
3. Flag negative order-item quantities and negative order totals for investigation.
4. Preserve the original recorded order totals and calculated order-item totals separately.
5. Investigate the recurring NGN 1,500 reconciliation difference without assuming its cause.
6. Treat each payment attempt as a separate transaction record.
7. Aggregate payment records appropriately before combining them with order-level or order-item-level data.
8. Account for missing product cost prices when calculating profit or margin.

### 8.3 Conclusion

The source data is suitable for proceeding with the data engineering pipeline, provided the identified quality issues are handled transparently.

The findings will inform the staging transformations, data quality tests and analytical models developed in subsequent stages of the project.

No changes have been made to the source database. All identified issues are to be handled within the data warehouse pipeline.

## 9. Implemented Data Quality Handling

The findings from the source-data assessment informed the staging transformations and analytical models developed for the data warehouse. The following table summarises how the identified issues are handled by the implemented pipeline.

| Data Quality Issue | Implemented Handling |
|---|---|
| Inconsistent order status values | The `stg_orders` model converts status values to lowercase and maps both `complete` and `completed` to `completed`. |
| Missing customer email and phone values | The `stg_customers` model preserves missing values without introducing artificial contact information or excluding the affected customer records. |
| Missing postal codes | The `stg_addresses` model preserves missing `postal_code` values without introducing artificial postal codes or excluding the affected address records. |
| Missing payment transaction references | The `stg_payments` model preserves missing transaction references. |
| Missing payment dates | The `stg_payments` model preserves the original missing `paid_at` values. In `fact_payments`, `created_at` is used as a fallback when deriving the payment date key. |
| Missing product cost prices | The `stg_products` model preserves missing `cost_price` values. These records remain available for analysis, but profit and margin calculations must account for missing costs. |
| Negative order-item quantities | The `stg_order_items` model and `fact_order_items` model retain the original negative quantities. Their corresponding gross, discount and net amounts are calculated using the original quantities. |
| Negative order total | The `fact_orders` model retains the original recorded `total_amount` without filtering or changing its value. |
| Order total reconciliation differences | Recorded order totals are retained in `fact_orders`, while order-item amounts are calculated separately in `fact_order_items`. This allows the two measures to be compared without assuming that the differences have been resolved. |
| Multiple payment attempts | Payment attempts are maintained separately in `fact_payments`, preserving individual payment records and statuses for appropriate financial analysis. |

### 9.1 Data Preservation and Investigation

The pipeline preserves the identified source-data anomalies rather than silently deleting records or changing questionable values.

This approach supports traceability and allows analysts to distinguish between source-data problems and transformation rules.

Some issues require further business investigation, particularly:

- The five negative order-item quantities, whose business meaning has not been established.
- The negative total recorded for order 300.
- The recurring NGN 1,500 differences between recorded order totals and calculated order-item totals.
- Missing product cost prices, which limit the reliability of profit and margin calculations.

These issues are documented for transparency and should be considered when interpreting analytical results.

The implemented transformations address selected standardisation and data-preservation requirements. They do not imply that every source-data anomaly has been resolved.


