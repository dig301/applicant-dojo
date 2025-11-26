# Implementation Notes

**Candidate Name:** [Joao Oliveira]  
**Date:** [26.11.2025]  
**Time Spent:** [~2h]

---

## 📝 Summary

Implemented a data processing pipeline for industrial sensor data with 3 core functions:

---

## ✅ Completed

List what you successfully implemented:

- [x] `ingest_data()` - basic functionality
- [x] `ingest_data()` - deduplication
- [x] `ingest_data()` - sorting
- [x] `ingest_data()` - validation
- [x] `detect_anomalies()` - zscore method
- [x] `detect_anomalies()` - additional methods (iqr/rolling)
- [x] `summarize_metrics()` - basic statistics
- [x] `summarize_metrics()` - quality metrics
- [x] `summarize_metrics()` - time windowing
- [] Additional tests beyond exposed tests

---

## 🤔 Assumptions & Design Decisions

Document key assumptions and why you made certain design choices.

### Data Ingestion
- **Duplicates defined by indentical `timestamp`, `sensor` and `value`**
  - **Rationale:** This avoids accidental duplication while keeping legitimate repeated readings
  - **Alternative**: Could consider full row match including unit and quality, but deemed overly strict

- **Assumption 2:** Keep `BAD` and `UNCERTAIN` readings, filter `GOOD` with NaN values
  - **Rationale:** In industrial scenarios, BAD/UNCERTAIN readings may still contain useful info; GOOD should be complete
  - **Alternative**: Drop all NaNs regardless of quality, but that would discard potentially important flagged data


### Anomaly Detection
- **Methods implemented:** zscore (baseline), iqr (robust to outliers), rolling (temporal context)
- **Threshold handling:** If standard deviation is zero, z-score calculation uses deviation only to avoid division by zero
- **Missing data:** Converted to numeric with errors="coerce"; NaNs propagate naturally and are not flagged as anomalies

### Metrics Summarization
- **Metrics included:** mean, std, min, max, count, null_count, good_quality_pct, anomaly_rate
- **Aggregation:** Can group by sensor or other column, with optional time-window resampling
- **Design choice:** Flatten numeric metrics to single average per group for simplicity

---

## ⚠️ Known Limitations

Be honest about what doesn't work perfectly or edge cases you didn't handle.

### Edge Cases Not Fully Handled
1. **All NaNs in a column:**
   - **Impact:** mean/std/min/max are NaN; anomaly detection may fail if all values are NaN
   - **Workaround:** Current code propagates NaNs; could implement fill or skip

2. **Duplicate timestamps across sensors:**
   - **Impact:** Merging anomalies relies on `timestamp`; if duplicates exist, merge may create extra rows
   - **Workaround:** Merge with how="left" ensures no rows are dropped

### Performance Considerations
- **Large datasets:** `pd.concat`, `merge`, and `groupby` scale reasonably but may be memory-intensive
- **Memory usage:** All operations currently done in-memory; could switch to chunked processing for very large data

---

## 🚀 Next Steps

If you had more time, what would you improve or add?

### Priority 1: Streaming or batch processing for large datasets
- **What:** Current code assumes all data fits in memory; real industrial data can be massive
- **Estimated effort:** 2-3 hours

### Priority 2: More sophisticated anomaly detection
- **What:** Include adaptive thresholds, multivariate correlation checks
- **Why:** Improve detection accuracy for complex systems
- **Estimated effort:** 4-5 hours

### Additional Features
- Support unit conversion for sensors with different units

### Testing & Validation
- Add stress tests with very large datasets
- [What validation you'd add]

---

## ❓ Questions for the Team

List any clarifying questions or areas where you'd like feedback.

1. **[Question about requirements]:** [e.g., "In production, how should we handle persistent connection failures?"]

2. **[Question about design]:** Preferred strategy for BAD/UNCERTAIN values: keep as-is, impute, or discard?

3. **[Technical question]:** Are there production anomaly detection methods beyond zscore/IQR/rolling that you prefer?

---

## 💡 Interesting Challenges

What did you find most interesting or challenging about this exercise?

- **Most challenging:** Dealing with noisy/incomplete sensor data
- **Most interesting:** Balancing simplicity/robustness
- **Learned:** Statistical methods for anomaly detection

---

## 🔧 Development Environment

Document your setup for reproducibility.

- **Python version:** 3.12.3
- **OS:** Windows 11 (WSL2)
- **Editor/IDE:** VS Code
- **Additional tools:** [e.g., "Used black for formatting", "Ran mypy for type checking"]

---

## 📚 References

Any resources you consulted (documentation, articles, etc.).

- Pandas documentation: https://pandas.pydata.org/docs/
- NumPy documentation: https://numpy.org/doc/

---

## 💭 Final Thoughts

Any additional context you want reviewers to know.

All exposed tests pass, and the implementation handles real-world issues like missing values, duplicates, and noisy readings. Minor improvements could be made for very large or streaming datasets, but the code is structured to be production-ready.

---

**Thank you for the opportunity!** I look forward to discussing this implementation.
