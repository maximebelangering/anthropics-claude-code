// Variables globales
let display = document.getElementById('display');
let expressionDisplay = document.getElementById('expression');
let currentExpression = '';
let lastResult = '';
let memory = 0;
let history = [];
let isDegree = true;

// Initialisation
document.addEventListener('DOMContentLoaded', function() {
    // Gestion des onglets
    const tabBtns = document.querySelectorAll('.tab-btn');
    tabBtns.forEach(btn => {
        btn.addEventListener('click', () => {
            const tabId = btn.dataset.tab;

            // Retirer la classe active de tous les boutons et contenus
            document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
            document.querySelectorAll('.tab-content').forEach(c => c.classList.remove('active'));

            // Ajouter la classe active au bouton et contenu sélectionnés
            btn.classList.add('active');
            document.getElementById(tabId).classList.add('active');
        });
    });

    // Gestion du mode DEG/RAD
    document.getElementById('degRadToggle').addEventListener('change', function() {
        isDegree = !this.checked;
    });

    // Gestion du clavier
    document.addEventListener('keydown', handleKeyboard);

    // Charger l'historique depuis localStorage
    loadHistory();
});

// Gestion du clavier
function handleKeyboard(e) {
    const key = e.key;

    if (key >= '0' && key <= '9') {
        append(key);
    } else if (key === '.') {
        append('.');
    } else if (key === '+') {
        appendOperator('+');
    } else if (key === '-') {
        appendOperator('-');
    } else if (key === '*') {
        appendOperator('*');
    } else if (key === '/') {
        e.preventDefault();
        appendOperator('/');
    } else if (key === 'Enter' || key === '=') {
        e.preventDefault();
        calculate();
    } else if (key === 'Escape') {
        clearDisplay();
    } else if (key === 'Backspace') {
        backspace();
    } else if (key === '(' || key === ')') {
        append(key);
    } else if (key === '^') {
        appendOperator('^');
    }
}

// Ajouter un caractère à l'expression
function append(value) {
    if (display.value === '0' && value !== '.') {
        display.value = '';
    }

    // Remplacer π et e par leurs valeurs pour l'évaluation
    if (value === 'π') {
        currentExpression += 'Math.PI';
        display.value += 'π';
    } else if (value === 'e' && !currentExpression.endsWith('e')) {
        currentExpression += 'Math.E';
        display.value += 'e';
    } else {
        currentExpression += value;
        display.value += value;
    }

    updateExpression();
}

// Ajouter une fonction
function appendFunction(func) {
    if (display.value === '0') {
        display.value = '';
    }

    currentExpression += func;
    display.value += func;
    updateExpression();
}

// Ajouter un opérateur
function appendOperator(op) {
    if (currentExpression === '' && lastResult !== '') {
        currentExpression = lastResult;
        display.value = lastResult;
    }

    currentExpression += op;

    // Affichage plus joli des opérateurs
    const displayOp = op === '*' ? '×' : op === '/' ? '÷' : op === '-' ? '−' : op;
    display.value += displayOp;

    updateExpression();
}

// Mettre à jour l'affichage de l'expression
function updateExpression() {
    expressionDisplay.textContent = display.value;
}

// Effacer tout
function clearDisplay() {
    display.value = '0';
    currentExpression = '';
    expressionDisplay.textContent = '';
}

// Effacer la dernière entrée
function clearEntry() {
    display.value = '0';
    currentExpression = '';
}

// Supprimer le dernier caractère
function backspace() {
    if (display.value.length > 1) {
        // Gérer les fonctions
        const functions = ['sin(', 'cos(', 'tan(', 'asin(', 'acos(', 'atan(', 'log(', 'ln(', 'exp(', 'sqrt(', 'cbrt(', 'abs(', 'floor(', 'ceil(', 'factorial('];

        for (let func of functions) {
            if (display.value.endsWith(func)) {
                display.value = display.value.slice(0, -func.length);
                currentExpression = currentExpression.slice(0, -func.length);
                updateExpression();
                return;
            }
        }

        // Gérer π et e
        if (display.value.endsWith('π')) {
            display.value = display.value.slice(0, -1);
            currentExpression = currentExpression.slice(0, -7); // 'Math.PI'
        } else if (display.value.endsWith('e') && currentExpression.endsWith('Math.E')) {
            display.value = display.value.slice(0, -1);
            currentExpression = currentExpression.slice(0, -6); // 'Math.E'
        } else {
            display.value = display.value.slice(0, -1);
            currentExpression = currentExpression.slice(0, -1);
        }
    } else {
        display.value = '0';
        currentExpression = '';
    }
    updateExpression();
}

// Changer le signe
function toggleSign() {
    if (currentExpression !== '' && currentExpression !== '0') {
        if (currentExpression.startsWith('-')) {
            currentExpression = currentExpression.slice(1);
            display.value = display.value.slice(1);
        } else {
            currentExpression = '-' + currentExpression;
            display.value = '-' + display.value;
        }
    }
}

// Calculer le résultat
function calculate() {
    if (currentExpression === '') return;

    try {
        let expr = currentExpression;

        // Remplacer les opérateurs d'affichage
        expr = expr.replace(/×/g, '*').replace(/÷/g, '/').replace(/−/g, '-');

        // Remplacer les fonctions par leurs équivalents JavaScript
        expr = expr.replace(/sin\(/g, isDegree ? 'Math.sin(degToRad(' : 'Math.sin(');
        expr = expr.replace(/cos\(/g, isDegree ? 'Math.cos(degToRad(' : 'Math.cos(');
        expr = expr.replace(/tan\(/g, isDegree ? 'Math.tan(degToRad(' : 'Math.tan(');

        // Fonctions inverses
        if (isDegree) {
            expr = expr.replace(/asin\(/g, 'radToDeg(Math.asin(');
            expr = expr.replace(/acos\(/g, 'radToDeg(Math.acos(');
            expr = expr.replace(/atan\(/g, 'radToDeg(Math.atan(');
        } else {
            expr = expr.replace(/asin\(/g, 'Math.asin(');
            expr = expr.replace(/acos\(/g, 'Math.acos(');
            expr = expr.replace(/atan\(/g, 'Math.atan(');
        }

        // Autres fonctions
        expr = expr.replace(/log\(/g, 'Math.log10(');
        expr = expr.replace(/ln\(/g, 'Math.log(');
        expr = expr.replace(/exp\(/g, 'Math.exp(');
        expr = expr.replace(/sqrt\(/g, 'Math.sqrt(');
        expr = expr.replace(/cbrt\(/g, 'Math.cbrt(');
        expr = expr.replace(/abs\(/g, 'Math.abs(');
        expr = expr.replace(/floor\(/g, 'Math.floor(');
        expr = expr.replace(/ceil\(/g, 'Math.ceil(');
        expr = expr.replace(/factorial\(/g, 'factorial(');

        // Gérer la puissance
        expr = expr.replace(/\^/g, '**');

        // Ajouter les parenthèses fermantes pour les fonctions trigo en mode degré
        if (isDegree) {
            let openParens = (expr.match(/degToRad\(/g) || []).length;
            let closeParens = 0;
            let result = '';
            let depth = 0;

            for (let i = 0; i < expr.length; i++) {
                result += expr[i];
                if (expr[i] === '(') depth++;
                if (expr[i] === ')') {
                    depth--;
                    if (openParens > closeParens && depth >= 0) {
                        closeParens++;
                    }
                }
            }
            expr = result;
        }

        // Évaluer l'expression
        const result = eval(expr);

        // Formater le résultat
        let formattedResult;
        if (Number.isInteger(result)) {
            formattedResult = result.toString();
        } else if (Math.abs(result) < 0.0001 || Math.abs(result) > 1e10) {
            formattedResult = result.toExponential(6);
        } else {
            formattedResult = parseFloat(result.toPrecision(10)).toString();
        }

        // Ajouter à l'historique
        addToHistory(display.value, formattedResult);

        // Mettre à jour l'affichage
        expressionDisplay.textContent = display.value + ' =';
        display.value = formattedResult;
        lastResult = formattedResult;
        currentExpression = formattedResult;

    } catch (error) {
        display.value = 'Erreur';
        setTimeout(() => {
            display.value = '0';
            currentExpression = '';
            expressionDisplay.textContent = '';
        }, 1500);
    }
}

// Conversion degrés en radians
function degToRad(deg) {
    return deg * (Math.PI / 180);
}

// Conversion radians en degrés
function radToDeg(rad) {
    return rad * (180 / Math.PI);
}

// Fonction factorielle
function factorial(n) {
    if (n < 0) return NaN;
    if (n === 0 || n === 1) return 1;
    if (n > 170) return Infinity;

    let result = 1;
    for (let i = 2; i <= n; i++) {
        result *= i;
    }
    return result;
}

// Fonctions mémoire
function memoryClear() {
    memory = 0;
}

function memoryRecall() {
    append(memory.toString());
}

function memoryAdd() {
    try {
        memory += parseFloat(display.value) || 0;
    } catch (e) {
        // Ignorer les erreurs
    }
}

function memorySubtract() {
    try {
        memory -= parseFloat(display.value) || 0;
    } catch (e) {
        // Ignorer les erreurs
    }
}

function memoryStore() {
    try {
        memory = parseFloat(display.value) || 0;
    } catch (e) {
        // Ignorer les erreurs
    }
}

// Historique
function addToHistory(expression, result) {
    const historyItem = { expression, result, timestamp: Date.now() };
    history.unshift(historyItem);

    // Limiter à 50 éléments
    if (history.length > 50) {
        history.pop();
    }

    saveHistory();
    renderHistory();
}

function renderHistory() {
    const historyContainer = document.getElementById('history');
    historyContainer.innerHTML = '';

    history.forEach((item, index) => {
        const div = document.createElement('div');
        div.className = 'history-item';
        div.innerHTML = `
            <span class="history-expression">${item.expression}</span>
            <span class="history-result">= ${item.result}</span>
        `;
        div.addEventListener('click', () => {
            currentExpression = item.result;
            display.value = item.result;
            updateExpression();

            // Retourner à l'onglet calculatrice
            document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
            document.querySelectorAll('.tab-content').forEach(c => c.classList.remove('active'));
            document.querySelector('[data-tab="calculator"]').classList.add('active');
            document.getElementById('calculator').classList.add('active');
        });
        historyContainer.appendChild(div);
    });
}

function clearHistory() {
    history = [];
    saveHistory();
    renderHistory();
}

function saveHistory() {
    localStorage.setItem('calculatorHistory', JSON.stringify(history));
}

function loadHistory() {
    const saved = localStorage.getItem('calculatorHistory');
    if (saved) {
        history = JSON.parse(saved);
        renderHistory();
    }
}

// Utiliser une constante
function useConstant(value) {
    currentExpression = value;
    display.value = value;
    updateExpression();

    // Retourner à l'onglet calculatrice
    document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
    document.querySelectorAll('.tab-content').forEach(c => c.classList.remove('active'));
    document.querySelector('[data-tab="calculator"]').classList.add('active');
    document.getElementById('calculator').classList.add('active');
}

// ==========================================
// CONVERSIONS D'UNITÉS
// ==========================================

// Conversion de longueur
const lengthUnits = {
    m: 1,
    km: 1000,
    cm: 0.01,
    mm: 0.001,
    in: 0.0254,
    ft: 0.3048,
    mi: 1609.344
};

function convertLength() {
    const value = parseFloat(document.getElementById('lengthValue').value);
    const from = document.getElementById('lengthFrom').value;
    const to = document.getElementById('lengthTo').value;

    if (isNaN(value)) {
        document.getElementById('lengthResult').textContent = 'Entrez une valeur valide';
        return;
    }

    const meters = value * lengthUnits[from];
    const result = meters / lengthUnits[to];

    document.getElementById('lengthResult').textContent = formatResult(result) + ' ' + to;
}

// Conversion de masse
const massUnits = {
    kg: 1,
    g: 0.001,
    mg: 0.000001,
    lb: 0.453592,
    oz: 0.0283495,
    t: 1000
};

function convertMass() {
    const value = parseFloat(document.getElementById('massValue').value);
    const from = document.getElementById('massFrom').value;
    const to = document.getElementById('massTo').value;

    if (isNaN(value)) {
        document.getElementById('massResult').textContent = 'Entrez une valeur valide';
        return;
    }

    const kg = value * massUnits[from];
    const result = kg / massUnits[to];

    document.getElementById('massResult').textContent = formatResult(result) + ' ' + to;
}

// Conversion de température
function convertTemp() {
    const value = parseFloat(document.getElementById('tempValue').value);
    const from = document.getElementById('tempFrom').value;
    const to = document.getElementById('tempTo').value;

    if (isNaN(value)) {
        document.getElementById('tempResult').textContent = 'Entrez une valeur valide';
        return;
    }

    // Convertir d'abord en Celsius
    let celsius;
    switch (from) {
        case 'C': celsius = value; break;
        case 'F': celsius = (value - 32) * 5/9; break;
        case 'K': celsius = value - 273.15; break;
    }

    // Puis convertir vers l'unité cible
    let result;
    switch (to) {
        case 'C': result = celsius; break;
        case 'F': result = celsius * 9/5 + 32; break;
        case 'K': result = celsius + 273.15; break;
    }

    document.getElementById('tempResult').textContent = formatResult(result) + ' °' + to;
}

// Conversion de pression
const pressureUnits = {
    Pa: 1,
    kPa: 1000,
    MPa: 1000000,
    bar: 100000,
    psi: 6894.757,
    atm: 101325
};

function convertPressure() {
    const value = parseFloat(document.getElementById('pressureValue').value);
    const from = document.getElementById('pressureFrom').value;
    const to = document.getElementById('pressureTo').value;

    if (isNaN(value)) {
        document.getElementById('pressureResult').textContent = 'Entrez une valeur valide';
        return;
    }

    const pascal = value * pressureUnits[from];
    const result = pascal / pressureUnits[to];

    document.getElementById('pressureResult').textContent = formatResult(result) + ' ' + to;
}

// Conversion d'énergie
const energyUnits = {
    J: 1,
    kJ: 1000,
    cal: 4.184,
    kcal: 4184,
    Wh: 3600,
    kWh: 3600000,
    eV: 1.602176634e-19
};

function convertEnergy() {
    const value = parseFloat(document.getElementById('energyValue').value);
    const from = document.getElementById('energyFrom').value;
    const to = document.getElementById('energyTo').value;

    if (isNaN(value)) {
        document.getElementById('energyResult').textContent = 'Entrez une valeur valide';
        return;
    }

    const joules = value * energyUnits[from];
    const result = joules / energyUnits[to];

    document.getElementById('energyResult').textContent = formatResult(result) + ' ' + to;
}

// Conversion de puissance
const powerUnits = {
    W: 1,
    kW: 1000,
    MW: 1000000,
    hp: 745.7,
    'BTU/h': 0.293071
};

function convertPower() {
    const value = parseFloat(document.getElementById('powerValue').value);
    const from = document.getElementById('powerFrom').value;
    const to = document.getElementById('powerTo').value;

    if (isNaN(value)) {
        document.getElementById('powerResult').textContent = 'Entrez une valeur valide';
        return;
    }

    const watts = value * powerUnits[from];
    const result = watts / powerUnits[to];

    document.getElementById('powerResult').textContent = formatResult(result) + ' ' + to;
}

// Formater le résultat des conversions
function formatResult(value) {
    if (Math.abs(value) < 0.0001 || Math.abs(value) > 1e10) {
        return value.toExponential(6);
    }
    return parseFloat(value.toPrecision(10)).toString();
}
