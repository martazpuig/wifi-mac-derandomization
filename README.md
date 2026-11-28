# Wi-Fi MAC De-randomization

This repository contains the notebooks and the logic used to analyse Wi-Fi Probe Requests for two works:

* **Bachelor's thesis:** "[Breaking Wi-Fi MAC Address Randomisation Security with Machine Learning](https://repositori.upf.edu/items/d88c883a-c8dd-43f4-bef4-ff4ef3e77beb)", published in the e-repository of Universitat Pompeu Fabra (UPF).
* **Poster paper:** "[Can Machine Learning Break Wi-Fi Privacy? A Study on MAC Address Randomization](https://mswimconf.com/2026/proceedings/mobiwac/0205_1189128.pdf)" by Marta Puig, Costas Michaelides, Lucia Pintor, Boris Bellalta and Francesc Wilhelmi, published in the [MSWiM 2026 proceedings](https://mswimconf.com/2026/proceedings.html) (also available on [arXiv](https://arxiv.org/abs/2606.25788)).

The purpose of this repository is to document the analysis pipeline: how Probe Request captures are processed, extended with timing and spatial features, and clustered to test whether devices can still be told apart despite MAC address randomisation.

The pipeline combines three kinds of information available to a passive eavesdropper:

* **Information Elements (IEs)**: header fields of the Probe Request, including the bitwise decomposition of the High Throughput (HT) capabilities field.
* **IFAT**: Inter-Probe Frame Arrival Time.
* **SRSSI**: Simulated Received Signal Strength Indication, using a Log-Normal Shadowing Model with dynamic variance.

Three eavesdropper scenarios can be simulated, depending on the RSSI information available. Each can be run with or without IFAT:

| Scenario | Eavesdropper | `RSSI_MODE` in `Merge_Captures.ipynb` |
| --- | --- | --- |
| Without RSSI | Relies only on the Probe Request headers | `none` |
| Single sniffer | One monitoring node: one SRSSI value per frame | `single` |
| Multi-sniffer | Three nodes in a triangle: three SRSSI values per frame | `multi` |

The frames are then grouped with unsupervised clustering (K-Means, DBSCAN and OPTICS), and the result is evaluated against the ground-truth labels. In the poster paper, DBSCAN reaches up to 89.6% global accuracy on 22 devices.

> **Data.** The Probe Request captures are not included in this repository. You can use your own captures or the public dataset of Pintor and Atzori [[1]](#references), on which this work builds (see also [[2]](#references)). Captures contain MAC addresses, SSIDs and timestamps, so use only data you are authorised to process, and keep your captures and results out of version control.

---

## Repository Structure

```
.
├── JSON_CSV_converter.ipynb
├── Probe_Frame_Analyser.ipynb
├── RSSI_simulator.ipynb
├── Merge_Captures.ipynb
├── Compute_IFAT.ipynb
├── Feature_Importance_and_Clustering.ipynb
├── app.py
├── diagram/
│   └── pipeline.svg
├── requirements.txt
├── CITATION.cff
├── LICENSE
├── .gitignore
└── README.md
```

The following folders are created locally when you run the pipeline and are ignored by Git:

```
JSON files/            Individual Captures/      Simulated RSSI/
Ground_Truth/          Ground_Truth_IFAT/        papermill_outputs/        Results/
```

---

## Data Folders

| Folder | Contents | Written by | Read by |
| --- | --- | --- | --- |
| `JSON files/` | Raw Wireshark captures in **JSON format** (pipeline input). | You (manual export) | `JSON_CSV_converter.ipynb` |
| `Individual Captures/` | One CSV per capture with the selected Probe Request header fields. | `JSON_CSV_converter.ipynb` | `Probe_Frame_Analyser.ipynb`, `RSSI_simulator.ipynb` |
| `Simulated RSSI/` | Captures with the **single-sniffer** RSSI column (`Simulated RSSI`). Its subfolder `Multi-Sniffer/` holds the **three-sniffer** version (`RSSI_Sniffer_1`, `RSSI_Sniffer_2`, `RSSI_Sniffer_3`). | `RSSI_simulator.ipynb` | `Merge_Captures.ipynb` |
| `Ground_Truth/` | Merged scenarios (5, 10, 15 and 22 devices) with a `label` column mapping each frame to its device. | `Merge_Captures.ipynb` | `Compute_IFAT.ipynb` |
| `Ground_Truth_IFAT/` | Same scenarios as `Ground_Truth/`, plus the **IFAT** feature. | `Compute_IFAT.ipynb` | `Feature_Importance_and_Clustering.ipynb` |
| `Results/` | One subfolder per scenario with the cluster plots (`.png`), `<scenario>_summary_metrics.csv` and `<scenario>_accuracy_results.csv`. | `Feature_Importance_and_Clustering.ipynb` | `app.py` |
| `papermill_outputs/` | Executed copies of `Feature_Importance_and_Clustering.ipynb` (with all printed results), one per scenario. | Papermill | – |

---

## Jupyter Notebooks

Each notebook is one step of the pipeline. The folders each step reads and writes are listed in the table above.

![Notebook pipeline: JSON_CSV_converter, RSSI_simulator, Merge_Captures, Compute_IFAT and Feature_Importance_and_Clustering, with Probe_Frame_Analyser as an optional side step](diagram/pipeline.svg)

### 1. `JSON_CSV_converter.ipynb`

* Converts Wireshark captures from JSON format to CSV, keeping only the relevant Probe Request header fields.
* Input: `JSON files/`. Output: `Individual Captures/`.

### 1b. `Probe_Frame_Analyser.ipynb` (optional)

* Analyses the Probe Requests of a single capture: keeps the wildcard-SSID frames, groups them by header information and lists the MAC addresses used by each group.
* Input: `Individual Captures/`.

### 2. `RSSI_simulator.ipynb`

* Simulates signal propagation with the Log-Normal Shadowing Model with Dynamic Variance (LNSM-DV) [[3]](#references), where shadowing is a distance-dependent function instead of a fixed noise value.
* **One sniffer** (the access point): adds the column `Simulated RSSI` and saves to `Simulated RSSI/`.
* **Three sniffers** (triangular topology): adds the columns `RSSI_Sniffer_1`, `RSSI_Sniffer_2` and `RSSI_Sniffer_3` and saves to `Simulated RSSI/Multi-Sniffer/`.
* Each device gets one RSSI value from its simulated position, and a random jitter of ±1 dB is added to every frame.
* Input: `Individual Captures/`. Output: `Simulated RSSI/` and `Simulated RSSI/Multi-Sniffer/`.

### 3. `Merge_Captures.ipynb`

* Merges the individual captures into a single CSV, ordered by time, to simulate Probe Request traffic from many devices (5, 10, 15 and 22).
* The `RSSI_MODE` setting selects the eavesdropper scenario (`none`, `single` for one sniffer, or `multi` for three sniffers), which also determines the input folder and the RSSI columns that are kept.
* Input: `Individual Captures/` (`none`), `Simulated RSSI/` (`single`) or `Simulated RSSI/Multi-Sniffer/` (`multi`). Output: `Ground_Truth/`.

### 4. `Compute_IFAT.ipynb`

* Computes the IFAT of each Probe Request, even when frames from different devices share the same CSV: frames are grouped into bursts (gaps shorter than 1 s), and the mean IFAT of each burst is assigned to all of its frames.
* Input: `Ground_Truth/`. Output: `Ground_Truth_IFAT/`.

### 5. `Feature_Importance_and_Clustering.ipynb`

* Trains two Random Forest models (without and with IFAT) for feature inspection.
* Clusters the Probe Requests with K-Means, DBSCAN and OPTICS, with and without IFAT.
* Prints the results in the notebook and saves plots, summary metrics and per-device accuracies.
* Input: `Ground_Truth_IFAT/`. Output: `Results/`.

### 6. `app.py` (optional)

* A Streamlit dashboard to compare the results of many scenarios and export them as Excel reports. It is not part of the analysis pipeline.
* Input: the CSVs in `Results/` (`<scenario>_summary_metrics.csv` and `<scenario>_accuracy_results.csv`). Output: downloaded `.xlsx` reports.
* See [Results dashboard](#results-dashboard-apppy) for how to run it.

---

## Results dashboard (`app.py`)

`app.py` reads the CSVs that `Feature_Importance_and_Clustering.ipynb` saves in `Results/` and shows them side by side, so results from many scenarios can be compared without opening each file.

**Install and run**

```bash
python -m pip install -r requirements.txt   # or only: streamlit pandas numpy matplotlib XlsxWriter
streamlit run app.py
```

Streamlit opens the dashboard in the browser. `streamlit` runs the app, `pandas` and `numpy` handle the tables, `matplotlib` provides the colour scale, and `XlsxWriter` writes the Excel files.

**How to use it.** The sidebar has two modes:

| Mode | Upload | Shows |
| --- | --- | --- |
| Summary Metrics | `*_summary_metrics.csv` files | Accuracy, precision, recall and parameters of K-Means, DBSCAN and OPTICS, without and with IFAT, one row per scenario plus the average (AVG). |
| Individual Accuracies | `*_accuracy_results.csv` files | A grid with the accuracy of every device for each algorithm, coloured from red (0) to green (1). |

1. Choose a mode in the sidebar.
2. Set the **number of devices** (Summary Metrics) or a **section label** (Individual Accuracies), for example the scenario size.
3. Upload all the CSVs of that group and press the **Add** button. Repeat for the other groups; each one becomes a section on the page.
4. Press **Download** to export the sections as an Excel report (`Summary_Report.xlsx` or `Accuracy_Grid_Report.xlsx`).
5. **Reset All** clears every section.

The name shown for each scenario is the filename without `_summary_metrics.csv` or `_accuracy_results.csv`. The files must keep the names and columns created by the notebook.

---

## Typical Workflow

1. Place the Wireshark JSON captures in `JSON files/`.
2. Run `JSON_CSV_converter.ipynb` to extract the relevant fields into CSV files.
3. (Optional) Inspect header combinations with `Probe_Frame_Analyser.ipynb`.
4. Simulate single- or multi-sniffer RSSI with `RSSI_simulator.ipynb`.
5. Merge the captures into scenarios with `Merge_Captures.ipynb`.
6. Add the IFAT feature with `Compute_IFAT.ipynb`.
7. Run feature importance and clustering with `Feature_Importance_and_Clustering.ipynb`.

### Running `Feature_Importance_and_Clustering.ipynb` automatically with Papermill

[Papermill](https://papermill.readthedocs.io) runs a notebook from the command line and replaces the values in its `parameters` cell. This lets you run the analysis on every scenario without opening the notebook.

The first cell of `Feature_Importance_and_Clustering.ipynb` is tagged `parameters` and defines:

| Parameter | Meaning |
| --- | --- |
| `csv_name` | Scenario CSV to analyse, from `Ground_Truth_IFAT/` (the notebook runs every algorithm with and without IFAT, so it needs the `time_diff` column). |
| `results_dir` | Folder where the plots and metrics are saved (`Results` by default). |

**1. Prepare the notebook.** Set the clustering parameters (`min_samples`, `xi`, `min_cluster_size`) in their sections of the notebook and save it. They are left empty on purpose, and Papermill cannot change them, because it only replaces the values in the `parameters` cell.

**2. Run one scenario.**

```bash
mkdir -p papermill_outputs

papermill Feature_Importance_and_Clustering.ipynb \
  papermill_outputs/run_01.ipynb \
  -p csv_name "Ground_Truth_IFAT/path/to/scenario.csv" \
  -p results_dir "Results"
```

**3. Run every scenario.** This loop finds every CSV under `Ground_Truth_IFAT/` and runs the notebook once for each:

```bash
mkdir -p papermill_outputs

find Ground_Truth_IFAT -name "*.csv" | while read -r csv; do
  name=$(basename "$csv" .csv)
  papermill Feature_Importance_and_Clustering.ipynb \
    "papermill_outputs/${name}.ipynb" \
    -p csv_name "$csv" \
    -p results_dir "Results"
done
```

Each run produces:

* an executed copy of the notebook in `papermill_outputs/`, with all the printed results;
* the plots, `<scenario>_summary_metrics.csv` and `<scenario>_accuracy_results.csv` in `Results/<scenario>/`, which can then be loaded into the [results dashboard](#results-dashboard-apppy).

The executed notebooks contain your results, so keep them out of version control.

---

## Environment

The notebooks were developed with Python 3.11.

```bash
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
python -m pip install -r requirements.txt
jupyter lab
```

`requirements.txt` lists everything for the notebooks and for `app.py`:

* `pandas`, `numpy`: data handling
* `matplotlib`: plots
* `scikit-learn`: preprocessing, Random Forest, clustering, metrics
* `scipy`: Hungarian algorithm
* `jupyter`: to run the notebooks
* `papermill`: parameterised runs (optional)
* `streamlit`, `XlsxWriter`: only for `app.py` (see [Results dashboard](#results-dashboard-apppy))

---

## References

1. L. Pintor and L. Atzori, "A dataset of labelled device Wi-Fi probe requests for MAC address de-randomization," *Computer Networks*, vol. 205, p. 108783, 2022.
2. L. Pintor, "Advancements in Wi-Fi-Based Passenger Counting and Crowd Monitoring: Techniques and Applications," Ph.D. dissertation, Univ. degli Studi di Cagliari, 2024.
3. J. Xu et al., "Distance measurement model based on RSSI in WSN," *Wireless Sensor Network*, vol. 2, pp. 606-611, 2010.

## License

The code is released under the [MIT License](LICENSE).
