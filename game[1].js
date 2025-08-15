// Game elements
const canvas = document.getElementById('gameCanvas');
const ctx = canvas.getContext('2d');
const balanceDisplay = document.getElementById('balance');
const statusContainer = document.getElementById('statusContainer');
const damageButton = document.getElementById('damageButton');
const critButton = document.getElementById('critButton');
const accuracyButton = document.getElementById('accuracyButton');
const recoveryButton = document.getElementById('recoveryButton');
const energyBar = document.getElementById('energyBar');
const comboBar = document.getElementById('comboBar');
const xpBar = document.getElementById('xpBar');
const hpBar = document.getElementById('hpBar');
const target1 = document.getElementById('target1');
const target2 = document.getElementById('target2');
const target3 = document.getElementById('target3');
const successMessage = document.getElementById('successMessage');
const failMessage = document.getElementById('failMessage');
const inventoryButton = document.getElementById('inventoryButton');
const inventoryContainer = document.getElementById('inventoryContainer');
const inventoryGrid = document.getElementById('inventoryGrid');
const closeInventory = document.querySelector('.close-inventory');

// Game variables
let dots = 10;
let dotSize = 10;
let clickPower = 1;
let damageCost = 10;
let critChance = 0.10;
let missChance = 0.35;
let critCost = 20;
let accuracyCost = 15;
let recoveryCost = 30;
let recoverySuccessChance = 0.5;
let energyRecoveryTime = 25000; // 25 seconds (25000 ms)
let energy = 100;
let maxEnergy = 100;
let comboCharge = 0;
let isComboActive = false;
let lastComboDecay = Date.now();
let xp = 0;
let level = 1;
let xpToNextLevel = 550;

// Dot growth system
let dotMaxSize = 10.5; // Starting dot size
const maxPossibleDotSize = 10 + 10_000 / 100; // Maximum possible dot size at 10k dots
let totalDamageDealt = 0; // Track total damage for drops
let lastDropAt = 0; // Last damage threshold where a drop occurred

const baseDotX = canvas.width / 2;
const baseDotY = canvas.height / 2;
let dotX = baseDotX;
let dotY = baseDotY;

let damageNumbers = [];
let particles = [];
let isRecovering = false;
let lastRecoveryTime = 0;
let autoRecoveryInterval;

// Target system
const targets = [
    { id: 'target1', range: [15, 35], color: '#00ff00' },
    { id: 'target2', range: [45, 65], color: '#ffff00' },
    { id: 'target3', range: [75, 95], color: '#ff0000' }
];

// Animation and input
let animationId;
let mouseX = 0, mouseY = 0;
let isMouseDown = false;
let lastClickTime = 0;

// Inventory system
let inventory = [];
const INVENTORY_SIZE = 25; // 5x5 grid
let hasNewItems = false;

// Item definitions
const ITEM_TYPES = {
    ENERGY_POTION: {
        name: 'Energy Potion',
        description: 'Restores 25 energy',
        rarity: 'common',
        color: '#00ff00',
        symbol: '🧪',
        effect: () => { energy = Math.min(maxEnergy, energy + 25); }
    },
    DOT_COIN: {
        name: 'Dot Coin',
        description: 'Adds 5 dots',
        rarity: 'common',
        color: '#ffff00',
        symbol: '🪙',
        effect: () => { dots += 5; }
    },
    DAMAGE_CRYSTAL: {
        name: 'Damage Crystal',
        description: 'Permanently increases damage by 1',
        rarity: 'rare',
        color: '#ff0000',
        symbol: '💎',
        effect: () => { clickPower += 1; }
    },
    CRIT_SHARD: {
        name: 'Crit Shard',
        description: 'Permanently increases crit chance by 1%',
        rarity: 'rare',
        color: '#ff00ff',
        symbol: '✨',
        effect: () => { critChance += 0.01; }
    },
    ACCURACY_LENS: {
        name: 'Accuracy Lens',
        description: 'Permanently increases accuracy by 2%',
        rarity: 'uncommon',
        color: '#00ffff',
        symbol: '🔍',
        effect: () => { missChance = Math.max(0, missChance - 0.02); }
    }
};

// Initialize the game
function init() {
    updateDisplay();
    updateTargets();
    updateEnergyBar();
    updateComboBar();
    updateXPBar();
    initializeInventory();
    
    // Start auto-recovery
    autoRecoveryInterval = setInterval(autoRecover, 1000);
    
    // Start game loop
    gameLoop();
    
    // Setup event listeners
    setupEventListeners();
}

function setupEventListeners() {
    // Canvas events
    canvas.addEventListener('mousedown', handleMouseDown);
    canvas.addEventListener('mouseup', handleMouseUp);
    canvas.addEventListener('mousemove', handleMouseMove);
    canvas.addEventListener('mouseleave', handleMouseLeave);
    
    // Touch events for mobile
    canvas.addEventListener('touchstart', handleTouchStart);
    canvas.addEventListener('touchend', handleTouchEnd);
    canvas.addEventListener('touchmove', handleTouchMove);
    
    // Button events
    damageButton.addEventListener('click', buyDamage);
    critButton.addEventListener('click', buyCrit);
    accuracyButton.addEventListener('click', buyAccuracy);
    recoveryButton.addEventListener('click', buyRecovery);
    
    // Inventory events
    inventoryButton.addEventListener('click', toggleInventory);
    closeInventory.addEventListener('click', closeInventoryPanel);
    
    // Prevent context menu on canvas
    canvas.addEventListener('contextmenu', (e) => e.preventDefault());
}

function handleMouseDown(e) {
    isMouseDown = true;
    handleClick(e);
}

function handleMouseUp(e) {
    isMouseDown = false;
}

function handleMouseMove(e) {
    const rect = canvas.getBoundingClientRect();
    mouseX = e.clientX - rect.left;
    mouseY = e.clientY - rect.top;
}

function handleMouseLeave(e) {
    isMouseDown = false;
}

function handleTouchStart(e) {
    e.preventDefault();
    const touch = e.touches[0];
    const rect = canvas.getBoundingClientRect();
    mouseX = touch.clientX - rect.left;
    mouseY = touch.clientY - rect.top;
    isMouseDown = true;
    handleClick(e);
}

function handleTouchEnd(e) {
    e.preventDefault();
    isMouseDown = false;
}

function handleTouchMove(e) {
    e.preventDefault();
    const touch = e.touches[0];
    const rect = canvas.getBoundingClientRect();
    mouseX = touch.clientX - rect.left;
    mouseY = touch.clientY - rect.top;
}

function handleClick(e) {
    if (energy <= 0) return;
    
    const rect = canvas.getBoundingClientRect();
    const clickX = e.clientX ? e.clientX - rect.left : mouseX;
    const clickY = e.clientY ? e.clientY - rect.top : mouseY;
    
    const distance = Math.sqrt((clickX - dotX) ** 2 + (clickY - dotY) ** 2);
    
    if (distance <= dotSize) {
        const now = Date.now();
        if (now - lastClickTime > 100) { // Prevent spam clicking
            performAttack(clickX, clickY);
            lastClickTime = now;
        }
    }
}

function performAttack(clickX, clickY) {
    energy--;
    
    // Check for miss
    if (Math.random() < missChance) {
        showDamageNumber(clickX, clickY, 'MISS', '#888');
        showMessage(failMessage, 'FAILED!');
        
        // Create miss particles
        createParticles(clickX, clickY, '#888', 3);
        
        updateDisplay();
        updateEnergyBar();
        return;
    }
    
    // Calculate damage
    let damage = clickPower;
    let isCrit = Math.random() < critChance;
    
    if (isCrit) {
        damage *= 2;
    }
    
    // Apply combo multiplier
    if (isComboActive) {
        damage = Math.floor(damage * 1.5);
    }
    
    // Add XP
    xp += damage;
    totalDamageDealt += damage;
    
    // Check for level up
    checkLevelUp();
    
    // Update combo
    comboCharge = Math.min(100, comboCharge + 10);
    if (comboCharge >= 100 && !isComboActive) {
        isComboActive = true;
        comboCharge = 100;
    }
    lastComboDecay = Date.now();
    
    // Add dots
    dots += damage;
    
    // Check for item drops
    checkForDrops(damage);
    
    // Show damage
    const color = isCrit ? '#ff0000' : '#000';
    const text = isCrit ? `${damage} CRIT!` : damage.toString();
    showDamageNumber(clickX, clickY, text, color);
    showMessage(successMessage, 'SUCCESS!');
    
    // Create particles
    const particleColor = isCrit ? '#ff0000' : '#00ff00';
    createParticles(clickX, clickY, particleColor, isCrit ? 8 : 5);
    
    // Update dot size based on total dots
    updateDotSize();
    
    // Update displays
    updateDisplay();
    updateEnergyBar();
    updateComboBar();
    updateXPBar();
    updateTargets();
}

function updateDotSize() {
    // Dot grows larger as you collect more dots
    const growth = Math.min(dots / 100, 100); // Max growth at 10k dots
    dotMaxSize = 10.5 + growth;
    dotSize = Math.min(dotMaxSize, dotSize + 0.01);
}

function checkForDrops(damage) {
    // Check if we've passed a drop threshold
    const dropThreshold = 100; // Drop every 100 damage
    const currentThreshold = Math.floor(totalDamageDealt / dropThreshold);
    const lastThreshold = Math.floor(lastDropAt / dropThreshold);
    
    if (currentThreshold > lastThreshold) {
        // Generate a random item
        const itemTypes = Object.keys(ITEM_TYPES);
        const randomType = itemTypes[Math.floor(Math.random() * itemTypes.length)];
        addItemToInventory(randomType);
        lastDropAt = totalDamageDealt;
    }
}

function addItemToInventory(itemType) {
    // Find existing item or create new one
    const existingItem = inventory.find(item => item.type === itemType);
    
    if (existingItem) {
        existingItem.count++;
    } else if (inventory.length < INVENTORY_SIZE) {
        inventory.push({
            type: itemType,
            count: 1
        });
    }
    
    hasNewItems = true;
    updateInventoryButton();
    updateInventoryDisplay();
}

function checkLevelUp() {
    while (xp >= xpToNextLevel) {
        xp -= xpToNextLevel;
        level++;
        xpToNextLevel = Math.floor(xpToNextLevel * 1.2); // Increase XP requirement by 20%
        
        // Level up benefits
        maxEnergy += 10;
        energy = maxEnergy; // Restore energy on level up
        
        showMessage(successMessage, `LEVEL UP! ${level}`);
    }
}

function showDamageNumber(x, y, text, color) {
    damageNumbers.push({
        x: x,
        y: y,
        text: text,
        color: color,
        life: 60,
        maxLife: 60
    });
}

function createParticles(x, y, color, count) {
    for (let i = 0; i < count; i++) {
        particles.push({
            x: x,
            y: y,
            vx: (Math.random() - 0.5) * 4,
            vy: (Math.random() - 0.5) * 4,
            color: color,
            life: 30,
            maxLife: 30,
            size: Math.random() * 3 + 1
        });
    }
}

function showMessage(element, text) {
    element.textContent = text;
    element.style.display = 'block';
    setTimeout(() => {
        element.style.display = 'none';
    }, 1000);
}

function autoRecover() {
    if (energy < maxEnergy && !isRecovering) {
        const recoveryAmount = Math.floor(maxEnergy / (energyRecoveryTime / 1000));
        energy = Math.min(maxEnergy, energy + recoveryAmount);
        updateDisplay();
        updateEnergyBar();
    }
    
    // Combo decay
    if (Date.now() - lastComboDecay > 2000 && comboCharge > 0) {
        comboCharge = Math.max(0, comboCharge - 5);
        if (comboCharge < 100) {
            isComboActive = false;
        }
        updateComboBar();
        lastComboDecay = Date.now();
    }
}

function buyDamage() {
    if (dots >= damageCost) {
        dots -= damageCost;
        clickPower++;
        damageCost = Math.floor(damageCost * 1.2);
        updateDisplay();
        updateButtons();
    }
}

function buyCrit() {
    if (dots >= critCost) {
        dots -= critCost;
        critChance += 0.005;
        critCost = Math.floor(critCost * 1.3);
        updateDisplay();
        updateButtons();
    }
}

function buyAccuracy() {
    if (dots >= accuracyCost) {
        dots -= accuracyCost;
        missChance = Math.max(0, missChance - 0.005);
        accuracyCost = Math.floor(accuracyCost * 1.25);
        updateDisplay();
        updateButtons();
    }
}

function buyRecovery() {
    if (dots >= recoveryCost) {
        dots -= recoveryCost;
        energyRecoveryTime = Math.max(1000, energyRecoveryTime - 200);
        recoveryCost = Math.floor(recoveryCost * 1.4);
        updateDisplay();
        updateButtons();
    }
}

function updateDisplay() {
    balanceDisplay.textContent = `${dots} DOT | ENERGY: ${energy}/${maxEnergy}`;
    
    // Update status display
    const statusDivs = statusContainer.querySelectorAll('div');
    statusDivs[0].innerHTML = `<span>⚔️</span>DMG: ${clickPower}`;
    statusDivs[1].innerHTML = `<span>💥</span>CRIT: ${Math.round(critChance * 100)}%`;
    statusDivs[2].innerHTML = `<span>🎯</span>ACCURACY: ${Math.round((1 - missChance) * 100)}%`;
    statusDivs[3].innerHTML = `<span>⏰</span>Energy Recovery Time: ${(energyRecoveryTime / 1000).toFixed(1)}s`;
    statusDivs[4].innerHTML = `<span>⬆️</span>LVL: ${level}`;
}

function updateButtons() {
    damageButton.textContent = `DMG +1`;
    damageButton.nextElementSibling.textContent = `COST: ${damageCost} DOT`;
    damageButton.disabled = dots < damageCost;
    
    critButton.textContent = `CRIT +0.5%`;
    critButton.nextElementSibling.textContent = `COST: ${critCost} DOT`;
    critButton.disabled = dots < critCost;
    
    accuracyButton.textContent = `ACCURACY +0.5%`;
    accuracyButton.nextElementSibling.textContent = `COST: ${accuracyCost} DOT`;
    accuracyButton.disabled = dots < accuracyCost;
    
    recoveryButton.textContent = `RECOVERY TIME -0.2s`;
    recoveryButton.nextElementSibling.textContent = `COST: ${recoveryCost} DOT`;
    recoveryButton.disabled = dots < recoveryCost;
}

function updateEnergyBar() {
    const percentage = (energy / maxEnergy) * 100;
    energyBar.style.width = `${percentage}%`;
    
    // Change color based on energy level
    if (percentage > 50) {
        energyBar.style.backgroundColor = '#00ff00';
    } else if (percentage > 25) {
        energyBar.style.backgroundColor = '#ffff00';
    } else {
        energyBar.style.backgroundColor = '#ff0000';
    }
}

function updateComboBar() {
    const percentage = comboCharge;
    comboBar.style.height = `${percentage}%`;
    
    if (isComboActive) {
        comboBar.style.backgroundColor = '#ff00ff';
    } else {
        comboBar.style.backgroundColor = '#800080';
    }
}

function updateXPBar() {
    const percentage = (xp / xpToNextLevel) * 100;
    xpBar.style.height = `${percentage}%`;
}

function updateTargets() {
    targets.forEach(target => {
        const element = document.getElementById(target.id);
        const [min, max] = target.range;
        const height = max - min;
        element.style.height = `${height}%`;
        element.style.bottom = `${min}%`;
        element.style.backgroundColor = target.color;
    });
}

// Inventory system
function initializeInventory() {
    inventoryGrid.innerHTML = '';
    for (let i = 0; i < INVENTORY_SIZE; i++) {
        const slot = document.createElement('div');
        slot.className = 'inventory-slot';
        slot.dataset.index = i;
        slot.addEventListener('click', () => useItem(i));
        inventoryGrid.appendChild(slot);
    }
    updateInventoryDisplay();
}

function updateInventoryDisplay() {
    const slots = inventoryGrid.querySelectorAll('.inventory-slot');
    
    slots.forEach((slot, index) => {
        slot.innerHTML = '';
        
        if (index < inventory.length) {
            const item = inventory[index];
            const itemType = ITEM_TYPES[item.type];
            
            const itemElement = document.createElement('div');
            itemElement.className = 'inventory-item';
            itemElement.style.color = itemType.color;
            itemElement.textContent = itemType.symbol;
            
            const countElement = document.createElement('div');
            countElement.className = 'inventory-item-count';
            countElement.textContent = item.count;
            
            itemElement.appendChild(countElement);
            slot.appendChild(itemElement);
            
            // Add tooltip
            slot.title = `${itemType.name}\n${itemType.description}`;
        }
    });
}

function useItem(index) {
    if (index < inventory.length) {
        const item = inventory[index];
        const itemType = ITEM_TYPES[item.type];
        
        // Use the item effect
        itemType.effect();
        
        // Decrease count
        item.count--;
        
        // Remove item if count reaches 0
        if (item.count <= 0) {
            inventory.splice(index, 1);
        }
        
        updateInventoryDisplay();
        updateDisplay();
        updateEnergyBar();
    }
}

function toggleInventory() {
    const isVisible = inventoryContainer.style.display === 'block';
    inventoryContainer.style.display = isVisible ? 'none' : 'block';
    
    if (!isVisible) {
        hasNewItems = false;
        updateInventoryButton();
    }
}

function closeInventoryPanel() {
    inventoryContainer.style.display = 'none';
    hasNewItems = false;
    updateInventoryButton();
}

function updateInventoryButton() {
    if (hasNewItems) {
        inventoryButton.classList.add('has-new');
    } else {
        inventoryButton.classList.remove('has-new');
    }
}

// Game loop
function gameLoop() {
    // Clear canvas
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    
    // Draw dot
    ctx.fillStyle = '#000';
    ctx.beginPath();
    ctx.arc(dotX, dotY, dotSize, 0, Math.PI * 2);
    ctx.fill();
    
    // Update and draw damage numbers
    for (let i = damageNumbers.length - 1; i >= 0; i--) {
        const dmg = damageNumbers[i];
        dmg.life--;
        dmg.y -= 2;
        
        const alpha = dmg.life / dmg.maxLife;
        ctx.fillStyle = dmg.color + Math.floor(alpha * 255).toString(16).padStart(2, '0');
        ctx.font = '12px "Press Start 2P"';
        ctx.fillText(dmg.text, dmg.x - 20, dmg.y);
        
        if (dmg.life <= 0) {
            damageNumbers.splice(i, 1);
        }
    }
    
    // Update and draw particles
    for (let i = particles.length - 1; i >= 0; i--) {
        const particle = particles[i];
        particle.life--;
        particle.x += particle.vx;
        particle.y += particle.vy;
        particle.vy += 0.1; // Gravity
        
        const alpha = particle.life / particle.maxLife;
        ctx.fillStyle = particle.color + Math.floor(alpha * 255).toString(16).padStart(2, '0');
        ctx.beginPath();
        ctx.arc(particle.x, particle.y, particle.size, 0, Math.PI * 2);
        ctx.fill();
        
        if (particle.life <= 0) {
            particles.splice(i, 1);
        }
    }
    
    // Continue game loop
    animationId = requestAnimationFrame(gameLoop);
}

// Initialize the game when the page loads
document.addEventListener('DOMContentLoaded', init);
