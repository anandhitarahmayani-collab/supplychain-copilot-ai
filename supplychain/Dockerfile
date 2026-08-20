FROM php:8.2-apache

# Ekstensi PHP yang dibutuhkan: pdo_mysql (buat koneksi database),
# curl (buat manggil API Python di ai_summary.php)
RUN apt-get update \
    && apt-get install -y --no-install-recommends libcurl4-openssl-dev \
    && docker-php-ext-install pdo pdo_mysql curl \
    && rm -rf /var/lib/apt/lists/*

# Set timezone & matikan tampilan warning/notice ke browser (biar ga "bocor"
# jadi HTML yang ngerusak response JSON). Tanpa ini, fungsi date() di kode PHP
# akan memicu warning karena image PHP resmi tidak set timezone default.
RUN { \
    echo 'date.timezone = Asia/Jakarta'; \
    echo 'display_errors = Off'; \
    echo 'log_errors = On'; \
    } > /usr/local/etc/php/conf.d/supplychain.ini

WORKDIR /var/www/html
