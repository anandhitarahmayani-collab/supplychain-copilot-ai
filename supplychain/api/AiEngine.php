<?php
/**
 * AiEngine.php
 * ============================================================
 * Port PHP dari scw_ai/ai_engine.py (rule-based explanation engine).
 *
 * Karena model machine learning aslinya disimpan dalam format
 * risk_model.pkl (scikit-learn, hanya bisa dijalankan di Python),
 * mesin AI di sisi PHP ini menggunakan pendekatan RULE-BASED yang
 * membandingkan nilai fitur tiap shipment terhadap statistik
 * historis (percentile p25/p50/p75/p90) dari seluruh dataset —
 * persis logika identify_causes() & generate_recommendations()
 * pada versi Python, sehingga hasil "penyebab" dan "rekomendasi"
 * tetap konsisten.
 *
 * Untuk skor risiko (risk_score_estimate) & level (LOW/MEDIUM/HIGH),
 * engine ini memakai dua sumber:
 *   1. Jika shipment sudah punya Risk_Score/Risk_Level dari dataset
 *      (data historis) -> dipakai langsung.
 *   2. Jika shipment baru / tidak ada nilai historis -> dihitung
 *      estimasi dari rule-based weighting (lihat estimateRisk()).
 * ============================================================
 */

class AiEngine
{
    private array $thresholds;
    private PDO $pdo;

    private const RISKY_WEATHER = [
        'Hurricane' => 'sangat parah',
        'Storm'     => 'parah',
    ];

    private const RISKY_TRANSPORT_NOTE = [
        'Sea'  => 'jalur laut cenderung lebih rentan keterlambatan akibat cuaca & kepadatan pelabuhan',
        'Rail' => 'jalur darat/kereta lintas negara rentan gangguan infrastruktur',
    ];

    private const RECOMMENDATION_MAP = [
        'Lead_Time_Days'            => 'Pertimbangkan rute/moda alternatif dengan lead time lebih pendek, atau tambah buffer stock di gudang tujuan untuk mengantisipasi keterlambatan.',
        'Geopolitical_Risk_Score'   => 'Pantau perkembangan situasi politik/keamanan di wilayah asal-tujuan, siapkan rute alternatif atau supplier cadangan di luar wilayah berisiko.',
        'Weather_Condition'         => 'Cek prakiraan cuaca H-3 sebelum keberangkatan, pertimbangkan penundaan singkat atau alihkan ke moda transportasi yang lebih tahan cuaca ekstrem.',
        'Carrier_Reliability_Score' => 'Evaluasi ulang carrier yang digunakan, pertimbangkan carrier dengan rekam jejak lebih baik atau tambahkan asuransi pengiriman.',
        'Distance_km'               => 'Pecah pengiriman menjadi beberapa checkpoint/leg untuk mempermudah monitoring di tengah perjalanan.',
        'Transport_Mode'            => 'Untuk barang bernilai tinggi atau sensitif waktu, pertimbangkan moda dengan variabilitas risiko lebih rendah.',
    ];

    private const OVERALL_ADVICE = [
        'HIGH'   => 'Risiko tinggi — disarankan ada tindakan mitigasi SEBELUM keberangkatan, bukan sekadar dipantau.',
        'MEDIUM' => 'Risiko sedang — cukup dipantau berkala dan siapkan rencana cadangan (contingency plan).',
        'LOW'    => 'Risiko rendah — proses pengiriman bisa berjalan normal sesuai prosedur standar.',
    ];

    public function __construct(?PDO $pdo = null)
    {
        $path = __DIR__ . '/feature_thresholds.json';
        $this->thresholds = json_decode(file_get_contents($path), true);
        if ($pdo) {
            $this->pdo = $pdo;
        }
    }

    /**
     * Identifikasi penyebab risiko (rule-based), dibandingkan
     * dengan statistik percentile histori dataset.
     */
    public function identifyCauses(array $shipment): array
    {
        $causes = [];

        $lt = (float) $shipment['Lead_Time_Days'];
        $th = $this->thresholds['Lead_Time_Days'];
        if ($lt >= $th['p90']) {
            $causes[] = [
                'factor'      => 'Lead_Time_Days',
                'severity'    => 'high',
                'description' => sprintf(
                    "Lead time %.1f hari — termasuk 10%% tertinggi dari histori pengiriman, jauh di atas rata-rata (median %.0f hari).",
                    $lt, $th['p50']
                ),
            ];
        } elseif ($lt >= $th['p75']) {
            $causes[] = [
                'factor'      => 'Lead_Time_Days',
                'severity'    => 'medium',
                'description' => sprintf(
                    "Lead time %.1f hari lebih panjang dari mayoritas pengiriman lain (di atas kuartil-3: %.0f hari).",
                    $lt, $th['p75']
                ),
            ];
        }

        $geo = (float) $shipment['Geopolitical_Risk_Score'];
        $th = $this->thresholds['Geopolitical_Risk_Score'];
        if ($geo >= $th['p90']) {
            $causes[] = [
                'factor'      => 'Geopolitical_Risk_Score',
                'severity'    => 'high',
                'description' => sprintf(
                    "Skor risiko geopolitik di rute ini %.1f/10 — sangat tinggi, menandakan potensi gangguan kebijakan/keamanan di negara asal atau tujuan.",
                    $geo
                ),
            ];
        } elseif ($geo >= $th['p75']) {
            $causes[] = [
                'factor'      => 'Geopolitical_Risk_Score',
                'severity'    => 'medium',
                'description' => sprintf("Skor risiko geopolitik %.1f/10 di atas rata-rata rute lain.", $geo),
            ];
        }

        $weather = $shipment['Weather_Condition'];
        if (isset(self::RISKY_WEATHER[$weather])) {
            $causes[] = [
                'factor'      => 'Weather_Condition',
                'severity'    => $weather === 'Hurricane' ? 'high' : 'medium',
                'description' => sprintf(
                    "Kondisi cuaca saat pengiriman: %s (%s), berpotensi menyebabkan keterlambatan atau kerusakan barang.",
                    $weather, self::RISKY_WEATHER[$weather]
                ),
            ];
        }

        $rel = (float) $shipment['Carrier_Reliability_Score'];
        $th = $this->thresholds['Carrier_Reliability_Score'];
        if ($rel <= $th['p25']) {
            $causes[] = [
                'factor'      => 'Carrier_Reliability_Score',
                'severity'    => 'medium',
                'description' => sprintf(
                    "Skor reliabilitas carrier %.2f — di bawah 25%% carrier dengan performa terendah.",
                    $rel
                ),
            ];
        }

        $dist = (float) $shipment['Distance_km'];
        $th = $this->thresholds['Distance_km'];
        if ($dist >= $th['p90']) {
            $causes[] = [
                'factor'      => 'Distance_km',
                'severity'    => 'low',
                'description' => sprintf(
                    "Jarak tempuh %s km termasuk salah satu rute terjauh, menambah eksposur waktu terhadap gangguan di sepanjang perjalanan.",
                    number_format($dist, 0, ',', '.')
                ),
            ];
        }

        $transport = $shipment['Transport_Mode'];
        if (isset(self::RISKY_TRANSPORT_NOTE[$transport]) && count($causes) > 0) {
            $causes[] = [
                'factor'      => 'Transport_Mode',
                'severity'    => 'low',
                'description' => sprintf("Moda transportasi %s: %s.", $transport, self::RISKY_TRANSPORT_NOTE[$transport]),
            ];
        }

        $severityRank = ['high' => 0, 'medium' => 1, 'low' => 2];
        usort($causes, fn($a, $b) => $severityRank[$a['severity']] <=> $severityRank[$b['severity']]);

        return $causes;
    }

    /**
     * Estimasi risk level & skor 0-100 untuk shipment BARU yang
     * belum punya label historis (Risk_Score/Risk_Level kosong).
     * Menggunakan bobot sederhana dari sinyal-sinyal utama, sebagai
     * pendekatan pengganti model Random Forest di sisi Python.
     */
    public function estimateRisk(array $shipment): array
    {
        $score = 10.0; // baseline

        $lt = (float) $shipment['Lead_Time_Days'];
        $th = $this->thresholds['Lead_Time_Days'];
        if ($lt >= $th['p90'])      $score += 35;
        elseif ($lt >= $th['p75'])  $score += 20;
        elseif ($lt >= $th['p50'])  $score += 8;

        $geo = (float) $shipment['Geopolitical_Risk_Score'];
        $th = $this->thresholds['Geopolitical_Risk_Score'];
        if ($geo >= $th['p90'])      $score += 22;
        elseif ($geo >= $th['p75'])  $score += 12;
        elseif ($geo >= $th['p50'])  $score += 5;

        $weather = $shipment['Weather_Condition'];
        if ($weather === 'Hurricane') $score += 20;
        elseif ($weather === 'Storm') $score += 12;
        elseif ($weather === 'Rain')  $score += 4;

        $rel = (float) $shipment['Carrier_Reliability_Score'];
        $th = $this->thresholds['Carrier_Reliability_Score'];
        if ($rel <= $th['p25']) $score += 10;

        $dist = (float) $shipment['Distance_km'];
        $th = $this->thresholds['Distance_km'];
        if ($dist >= $th['p90']) $score += 5;

        $score = max(0, min(100, $score));

        if ($score >= 65) {
            $level = 'HIGH';
        } elseif ($score >= 35) {
            $level = 'MEDIUM';
        } else {
            $level = 'LOW';
        }

        return [
            'risk_level'           => $level,
            'risk_score_estimate'  => round($score, 1),
        ];
    }

    public function generateRecommendations(array $causes): array
    {
        $recs = [];
        $seen = [];
        foreach ($causes as $c) {
            $factor = $c['factor'];
            if (isset(self::RECOMMENDATION_MAP[$factor]) && !isset($seen[$factor])) {
                $recs[] = self::RECOMMENDATION_MAP[$factor];
                $seen[$factor] = true;
            }
        }
        if (empty($recs)) {
            $recs[] = 'Tidak ada faktor risiko dominan yang terdeteksi, lanjutkan proses pengiriman standar.';
        }
        return $recs;
    }

    /**
     * Fungsi utama: gabungkan semua jadi 1 laporan AI siap tampil.
     * $shipment adalah array asosiatif 1 baris data shipment
     * (baik dari tabel shipments maupun input baru dari user).
     */
    public function generateReport(array $shipment): array
    {
        $causes = $this->identifyCauses($shipment);

        // Kalau shipment sudah punya Risk_Score/Risk_Level historis, pakai itu.
        // Kalau tidak ada (shipment baru), estimasi pakai rule-based scorer.
        if (isset($shipment['Risk_Level']) && isset($shipment['Risk_Score']) && $shipment['Risk_Level'] !== '') {
            $riskLevel = $shipment['Risk_Level'];
            $riskScore = (float) $shipment['Risk_Score'];
        } else {
            $estimate = $this->estimateRisk($shipment);
            $riskLevel = $estimate['risk_level'];
            $riskScore = $estimate['risk_score_estimate'];
        }

        $recommendations = $this->generateRecommendations($causes);

        if (!empty($causes)) {
            $topCauses = array_slice($causes, 0, 2);
            $causeText = implode(' ', array_column($topCauses, 'description'));
        } else {
            $causeText = 'Tidak ditemukan faktor risiko yang menonjol dibanding pengiriman lain.';
        }

        $summary = sprintf(
            "Pengiriman %s dari %s ke %s diprediksi berisiko %s (skor estimasi %s/100). %s %s",
            $shipment['Shipment_ID'] ?? '-',
            $shipment['Origin_Port'] ?? '-',
            $shipment['Destination_Port'] ?? '-',
            $riskLevel,
            $riskScore,
            $causeText,
            self::OVERALL_ADVICE[$riskLevel] ?? ''
        );

        return [
            'shipment_id'      => $shipment['Shipment_ID'] ?? null,
            'risk_level'       => $riskLevel,
            'risk_score_estimate' => $riskScore,
            'causes'           => $causes,
            'recommendations'  => $recommendations,
            'summary_text'     => trim($summary),
        ];
    }
}
