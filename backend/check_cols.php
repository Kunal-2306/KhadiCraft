<?php
define('LARAVEL_START', microtime(true));
require __DIR__.'/vendor/autoload.php';
$app = require_once __DIR__.'/bootstrap/app.php';
$app->make(Illuminate\Contracts\Http\Kernel::class);
$pdo = $app->make('db')->connection()->getPdo();
$cols = $pdo->query('PRAGMA table_info(order_items)')->fetchAll(PDO::FETCH_ASSOC);
foreach($cols as $c) { echo $c['name'].', '; }
echo PHP_EOL;
