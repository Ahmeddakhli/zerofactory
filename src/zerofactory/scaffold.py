"""Laravel product scaffold overlay + standalone preview.

Generates an original, professional starter overlay for a fresh Laravel app
(auth roles, RTL layout, core CRUD pattern, feature tests) plus a static
preview page. It never overwrites existing files unless force=True, and it
never writes .env or secrets. Laravel itself is MIT; no framework code is
vendored here — `composer create-project laravel/laravel` remains the base.
"""
from __future__ import annotations

import html
from pathlib import Path

LAYOUT = """<!DOCTYPE html>
<html lang="{{ app()->getLocale() }}" dir="{{ app()->getLocale() === 'ar' ? 'rtl' : 'ltr' }}">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>@yield('title', config('app.name'))</title>
<style>
:root{--bg:#0f172a;--card:#ffffff;--ink:#0f172a;--muted:#475569;--accent:#0e7490}
*{box-sizing:border-box}body{margin:0;font-family:system-ui,'Segoe UI',Tahoma,sans-serif;background:#f1f5f9;color:var(--ink);font-size:16px;line-height:1.6}
header{background:var(--bg);color:#fff;padding:16px 20px;display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px}
header a{color:#fff;text-decoration:none;font-weight:700}
main{max-width:1100px;margin:0 auto;padding:24px 16px}
.card{background:var(--card);border-radius:14px;padding:20px;box-shadow:0 2px 10px rgba(15,23,42,.08);margin-bottom:16px}
.btn{display:inline-block;background:var(--accent);color:#fff;padding:10px 18px;border-radius:10px;text-decoration:none;border:0;cursor:pointer;font-size:16px}
input,select,textarea{width:100%;padding:10px;border:1px solid #cbd5e1;border-radius:10px;font-size:16px;margin:4px 0 12px}
label{font-weight:600}.error{color:#b91c1c}.muted{color:var(--muted)}
table{width:100%;border-collapse:collapse}th,td{padding:10px;border-bottom:1px solid #e2e8f0;text-align:start}
@media(max-width:640px){main{padding:16px 10px}.card{padding:14px}}
</style>
</head>
<body>
<header><a href="{{ route('home') }}">{{ config('app.name') }}</a>
<nav>@auth <span>{{ auth()->user()->name }}</span> @else <a href="{{ route('login') }}">Login</a> @endauth</nav></header>
<main>@yield('content')</main>
</body></html>
"""

HOME = """@extends('layouts.app')
@section('title', $title)
@section('content')
<div class="card"><h1>{{ $title }}</h1><p class="muted">{{ $summary }}</p>
<a class="btn" href="{{ route('items.index') }}">{{ __('Get started') }}</a></div>
@endsection
"""

ITEM_MODEL = """<?php
namespace App\\Models;
use Illuminate\\Database\\Eloquent\\Factories\\HasFactory;
use Illuminate\\Database\\Eloquent\\Model;
class Item extends Model
{
    use HasFactory;
    protected $fillable = ['name', 'description', 'status', 'owner_id'];
    public function owner() { return $this->belongsTo(User::class, 'owner_id'); }
    public function scopeSearch($q, ?string $term) {
        return $q->when($term, fn ($qq) => $qq->where('name', 'like', "%{$term}%"));
    }
}
"""

ITEM_CONTROLLER = """<?php
namespace App\\Http\\Controllers;
use App\\Http\\Requests\\StoreItemRequest;
use App\\Models\\Item;
use Illuminate\\Http\\Request;
class ItemController extends Controller
{
    public function index(Request $request) {
        $items = Item::query()->search($request->string('q')->toString())
            ->latest()->paginate(15)->withQueryString();
        return view('items.index', compact('items'));
    }
    public function create() { $this->authorize('create', Item::class); return view('items.create'); }
    public function store(StoreItemRequest $request) {
        $item = Item::create([...$request->validated(), 'owner_id' => $request->user()->id]);
        return redirect()->route('items.index')->with('status', __('Created.'));
    }
}
"""

ITEM_REQUEST = """<?php
namespace App\\Http\\Requests;
use Illuminate\\Foundation\\Http\\FormRequest;
class StoreItemRequest extends FormRequest
{
    public function authorize(): bool { return $this->user() !== null; }
    public function rules(): array {
        return ['name' => ['required', 'string', 'max:120'],
                'description' => ['nullable', 'string', 'max:2000'],
                'status' => ['required', 'in:active,inactive']];
    }
}
"""

ITEM_POLICY = """<?php
namespace App\\Policies;
use App\\Models\\Item;
use App\\Models\\User;
class ItemPolicy
{
    public function viewAny(?User $user): bool { return true; }
    public function create(User $user): bool { return in_array($user->role, ['admin', 'staff'], true); }
    public function update(User $user, Item $item): bool {
        return $user->role === 'admin' || $item->owner_id === $user->id;
    }
}
"""

MIGRATION = """<?php
use Illuminate\\Database\\Migrations\\Migration;
use Illuminate\\Database\\Schema\\Blueprint;
use Illuminate\\Support\\Facades\\Schema;
return new class extends Migration {
    public function up(): void {
        Schema::create('items', function (Blueprint $table) {
            $table->id();
            $table->foreignId('owner_id')->constrained()->cascadeOnDelete();
            $table->string('name');
            $table->text('description')->nullable();
            $table->string('status')->default('active')->index();
            $table->timestamps();
        });
        if (!Schema::hasColumn('users', 'role')) {
            Schema::table('users', fn (Blueprint $t) => $t->string('role')->default('customer')->index());
        }
    }
    public function down(): void { Schema::dropIfExists('items'); }
};
"""

ITEMS_INDEX = """@extends('layouts.app')
@section('content')
<div class="card"><h1>{{ __('Items') }}</h1>
<form method="get"><label>{{ __('Search') }}<input name="q" value="{{ request('q') }}"></label>
<button class="btn">{{ __('Search') }}</button></form>
@forelse($items as $item)<p><strong>{{ $item->name }}</strong> — {{ $item->status }}</p>
@empty<p class="muted">{{ __('No items yet.') }}</p>@endforelse
{{ $items->links() }}</div>
@endsection
"""

ITEMS_CREATE = """@extends('layouts.app')
@section('content')
<div class="card"><h1>{{ __('New item') }}</h1>
<form method="post" action="{{ route('items.store') }}">@csrf
<label>{{ __('Name') }}<input name="name" value="{{ old('name') }}" required></label>
@error('name')<p class="error">{{ $message }}</p>@enderror
<label>{{ __('Description') }}<textarea name="description">{{ old('description') }}</textarea></label>
<label>{{ __('Status') }}<select name="status"><option value="active">active</option>
<option value="inactive">inactive</option></select></label>
<button class="btn">{{ __('Save') }}</button></form></div>
@endsection
"""

FEATURE_TEST = """<?php
namespace Tests\\Feature;
use App\\Models\\Item;
use App\\Models\\User;
use Illuminate\\Foundation\\Testing\\RefreshDatabase;
use Tests\\TestCase;
class ItemFlowTest extends TestCase
{
    use RefreshDatabase;
    public function test_staff_can_create_item_and_guest_cannot(): void {
        $staff = User::factory()->create(['role' => 'staff']);
        $this->actingAs($staff)->post(route('items.store'),
            ['name' => 'First', 'status' => 'active'])->assertRedirect(route('items.index'));
        $this->assertDatabaseHas('items', ['name' => 'First']);
        auth()->logout();
        $this->post(route('items.store'), ['name' => 'X', 'status' => 'active'])
            ->assertRedirect(route('login'));
    }
    public function test_validation_rejects_empty_name_without_partial_record(): void {
        $staff = User::factory()->create(['role' => 'staff']);
        $this->actingAs($staff)->post(route('items.store'), ['name' => '', 'status' => 'active'])
            ->assertSessionHasErrors('name');
        $this->assertDatabaseCount('items', 0);
    }
}
"""

ROUTES_SNIPPET = """<?php
// Append to routes/web.php (review before merging — factory never auto-merges).
use App\\Http\\Controllers\\ItemController;
use Illuminate\\Support\\Facades\\Route;
Route::view('/', 'home', ['title' => config('app.name'), 'summary' => ''])->name('home');
Route::get('/items', [ItemController::class, 'index'])->name('items.index');
Route::middleware('auth')->group(function () {
    Route::get('/items/create', [ItemController::class, 'create'])->name('items.create');
    Route::post('/items', [ItemController::class, 'store'])->name('items.store');
});
"""

FILES = {
    "resources/views/layouts/app.blade.php": LAYOUT,
    "resources/views/home.blade.php": HOME,
    "resources/views/items/index.blade.php": ITEMS_INDEX,
    "resources/views/items/create.blade.php": ITEMS_CREATE,
    "app/Models/Item.php": ITEM_MODEL,
    "app/Http/Controllers/ItemController.php": ITEM_CONTROLLER,
    "app/Http/Requests/StoreItemRequest.php": ITEM_REQUEST,
    "app/Policies/ItemPolicy.php": ITEM_POLICY,
    "database/migrations/2026_01_01_000001_create_items_table.php": MIGRATION,
    "tests/Feature/ItemFlowTest.php": FEATURE_TEST,
    "routes/factory-items.php": ROUTES_SNIPPET,
}


def scaffold(target: str | Path, prd, force: bool = False) -> dict:
    root = Path(target)
    root.mkdir(parents=True, exist_ok=True)
    written, skipped = [], []
    for rel, content in FILES.items():
        path = root / rel
        if path.exists() and not force:
            skipped.append(rel)
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content)
        written.append(rel)
    preview = root / "preview.html"
    preview.write_text(preview_html(prd))
    written.append("preview.html")
    return {"target": str(root), "written": written, "skipped": skipped}


def preview_html(prd) -> str:
    features = "".join(f"<li>{html.escape(f)}</li>" for f in prd.features)
    direction = "rtl" if prd.rtl else "ltr"
    lang = "ar" if prd.rtl else "en"
    return f"""<!DOCTYPE html>
<html lang="{lang}" dir="{direction}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(prd.title)} — Preview</title>
<style>body{{font-family:system-ui,Tahoma,sans-serif;background:#f1f5f9;color:#0f172a;margin:0;font-size:17px;line-height:1.7}}
header{{background:#0f172a;color:#fff;padding:28px 20px}}main{{max-width:900px;margin:auto;padding:20px}}
.card{{background:#fff;border-radius:14px;padding:20px;box-shadow:0 2px 10px rgba(15,23,42,.08)}}
.btn{{display:inline-block;background:#0e7490;color:#fff;padding:12px 20px;border-radius:10px;text-decoration:none}}</style>
</head><body><header><h1>{html.escape(prd.title)}</h1><p>{html.escape(prd.summary)}</p></header>
<main><div class="card"><h2>Features</h2><ul>{features}</ul>
<p><a class="btn" href="#">Get started</a></p>
<p>Idea: {html.escape(prd.idea)}</p></div></main></body></html>
"""
