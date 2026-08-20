<?php
/**
 * api/ai_summary.php
 * ============================================================
 * Endpoint inti AI Copilot — satu-satunya alur interaksi utama
 * aplikasi ini (input pertanyaan -> output AI).
 *
 * GET  /api/ai_summary.php?shipment_id=SC-10000
 *      -> generate laporan AI untuk 1 shipment spesifik
 *
 * POST /api/ai_summary.php
 *      body opsi 1 (laporan untuk 1 shipment spesifik):
 *        { "shipment_id": "SC-10000" }
 *      body opsi 2 (pertanyaan bebas berbahasa natural, diteruskan ke
 *        AI Copilot Python yang pakai Gemini + tool calling):
 *        { "question": "rute mana yang risikonya paling tinggi?" }
 *
 * Semua endpoint butuh login (session).
 * ============================================================
 */

require_once __DIR__ . '/../config/database.php';
require_once __DIR__ . '/Response.php';
require_once __DIR__ . '/AuthHelper.php';
require_once __DIR__ . '/AiEngine.php';

header('Access-Control-Allow-Origin: *');
header('Access-Control-Allow-Credentials: true');
header('Access-Control-Allow-Methods: GET, POST, OPTIONS');
header('Access-Control-Allow-Headers: Content-Type');

if ($_SERVER['REQUEST_METHOD'] === 'OPTIONS') {
    http_response_code(204);
    exit;
}

$pdo = getKoneksi();
$auth = new Auth($pdo);
$currentUser = $auth->requireAuth();
$aiEngine = new AiEngine($pdo);

$method = $_SERVER['REQUEST_METHOD'];

function getShipmentRow(PDO $pdo, string $shipmentId): ?array
{
    $stmt = $pdo->prepare("SELECT * FROM shipments WHERE Shipment_ID = :sid LIMIT 1");
    $stmt->execute(['sid' => $shipmentId]);
    return $stmt->fetch() ?: null;
}

/**
 * Panggil AI Copilot Python (Gemini API + model ML + tool calling) buat
 * pertanyaan bebas/natural. Ini yang bikin AI Copilot beneran "ngerti"
 * bahasa natural, bukan cuma cocokin kata kunci.
 *
 * Endpoint Python (api.py) harus jalan duluan: `python api.py`
 * di folder scw_ai, aktif di http://localhost:8000
 */
function callPythonCopilot(string $sessionId, string $message): array
{
    $payload = json_encode([
        'session_id' => $sessionId,
        'message'    => $message,
    ]);

    // Manual (XAMPP): default ke 127.0.0.1:8000
    // Docker Compose: otomatis kebaca AI_API_URL dari environment (misal http://ai-api:8000/chat)
    $aiApiUrl = getenv('AI_API_URL') ?: 'http://127.0.0.1:8000/chat';
    $ch = curl_init($aiApiUrl);
    curl_setopt_array($ch, [
        CURLOPT_POST           => true,
        CURLOPT_POSTFIELDS     => $payload,
        CURLOPT_HTTPHEADER     => ['Content-Type: application/json'],
        CURLOPT_RETURNTRANSFER => true,
        CURLOPT_TIMEOUT        => 30, // Gemini butuh beberapa detik buat mikir
        CURLOPT_PROXY          => '',              // paksa TIDAK lewat proxy apapun
        CURLOPT_NOPROXY        => '127.0.0.1,localhost', // pastiin localhost dikecualikan dari proxy
    ]);
    $response = curl_exec($ch);
    $httpCode = curl_getinfo($ch, CURLINFO_HTTP_CODE);
    $curlError = curl_error($ch);
    curl_close($ch);

    if ($curlError || $httpCode !== 200) {
        // Python API-nya mati/ga jalan -> kasih tau apa adanya, JANGAN pura-pura sukses
        // (sementara ditampilin detailnya biar gampang di-debug; nanti kalau udah stabil boleh disederhanain lagi)
        return [
            'ok' => false,
            'narrative' => sprintf(
                'AI Copilot (Python) sedang tidak aktif. Detail: curl_error="%s", http_code=%s, response="%s"',
                $curlError ?: '(tidak ada)',
                $httpCode,
                substr((string) $response, 0, 300)
            ),
        ];
    }

    $data = json_decode($response, true);
    return [
        'ok' => true,
        'narrative' => $data['answer'] ?? 'Maaf, tidak ada jawaban yang bisa ditampilkan.',
    ];
}

switch ($method) {

    // ------------------------------------------------------------
    // GET: generate laporan AI untuk 1 shipment (misal saat user ketik ID shipment)
    // ------------------------------------------------------------
    case 'GET':
        $shipmentId = $_GET['shipment_id'] ?? null;
        if (!$shipmentId) {
            Response::error('Parameter shipment_id wajib disertakan.', 400);
        }

        $shipment = getShipmentRow($pdo, $shipmentId);
        if (!$shipment) {
            Response::error("Shipment '{$shipmentId}' tidak ditemukan di dataset.", 404);
        }

        $report = $aiEngine->generateReport($shipment);
        Response::success($report, 'Laporan AI berhasil digenerate.');
        break;

    // ------------------------------------------------------------
    // POST: generate laporan (per-shipment ATAU pertanyaan bebas)
    // ------------------------------------------------------------
    case 'POST':
        $body = json_decode(file_get_contents('php://input'), true) ?? [];

        // --- Mode 1: generate laporan untuk 1 shipment spesifik ---
        if (!empty($body['shipment_id'])) {
            $shipment = getShipmentRow($pdo, $body['shipment_id']);
            if (!$shipment) {
                Response::error("Shipment '{$body['shipment_id']}' tidak ditemukan di dataset.", 404);
            }

            $report = $aiEngine->generateReport($shipment);
            Response::success($report, 'Laporan AI berhasil digenerate.');
            break;
        }

        // --- Mode 2: pertanyaan bebas -> diteruskan ke AI Copilot Python ---
        // (Gemini API + model ML terlatih + tool calling, bukan keyword-matching)
        $question = $body['question'] ?? null;

        if (!$question) {
            Response::error('Field question wajib diisi untuk mode tanya bebas.', 400);
        }

        // session_id per user, biar Gemini inget histori percakapan tiap manajer
        $sessionId = 'user_' . $currentUser['id'];

        $aiResult = callPythonCopilot($sessionId, $question);

        $result = [
            'narrative' => $aiResult['narrative'],
            'question'  => $question,
        ];

        Response::success($result, 'Query AI Copilot berhasil diproses.');
        break;

    default:
        Response::error('Method tidak didukung.', 405);
}
