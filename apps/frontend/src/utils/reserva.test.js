import { describe, expect, it } from 'vitest'

import {
  FORM_RESERVA_INICIAL,
  alternarItem,
  formatarData,
  formatarMoeda,
  linhasDaSimulacao,
  montarPayloadReserva,
  paraInteiro,
} from './reserva'

describe('formatarMoeda', () => {
  it('formata com duas casas decimais e prefixo R$', () => {
    expect(formatarMoeda(200)).toBe('R$ 200.00')
    expect(formatarMoeda(99.5)).toBe('R$ 99.50')
  })

  it('formata zero', () => {
    expect(formatarMoeda(0)).toBe('R$ 0.00')
  })
})

describe('formatarData', () => {
  it('formata a data no padrão brasileiro', () => {
    expect(formatarData('2026-03-10T12:00:00')).toBe('10/03/2026')
  })
})

describe('paraInteiro', () => {
  it('converte texto numérico em inteiro', () => {
    expect(paraInteiro('3')).toBe(3)
    expect(paraInteiro('12abc')).toBe(12)
  })

  it('devolve o padrão quando não é número', () => {
    expect(paraInteiro('')).toBe(0)
    expect(paraInteiro('abc', 1)).toBe(1)
  })
})

describe('alternarItem', () => {
  it('inclui o id quando ele não está na lista', () => {
    expect(alternarItem([1, 2], 3)).toEqual([1, 2, 3])
  })

  it('remove o id quando ele já está na lista', () => {
    expect(alternarItem([1, 2, 3], 2)).toEqual([1, 3])
  })

  it('não altera a lista original', () => {
    const lista = [1, 2]
    alternarItem(lista, 3)
    expect(lista).toEqual([1, 2])
  })
})

describe('montarPayloadReserva', () => {
  it('junta o quarto_id com os campos do formulário', () => {
    const payload = montarPayloadReserva(7, FORM_RESERVA_INICIAL)

    expect(payload.quarto_id).toBe(7)
    expect(payload.tipo_tarifa).toBe('REEMBOLSAVEL')
    expect(payload.servico_ids).toEqual([])
  })
})

describe('linhasDaSimulacao', () => {
  const base = {
    num_diarias: 3,
    subtotal: 600,
    multiplicador_temporada: 1,
    extras: 0,
    desconto: 0,
    valor_servicos: 0,
  }

  it('mostra só as diárias quando não há extras, desconto ou serviços', () => {
    const linhas = linhasDaSimulacao(base)

    expect(linhas).toEqual([{ label: '3 diária(s)', valor: 'R$ 600.00' }])
  })

  it('inclui a linha de temporada quando o multiplicador é maior que 1', () => {
    const linhas = linhasDaSimulacao({ ...base, multiplicador_temporada: 1.5 })

    expect(linhas.map((l) => l.label)).toContain('Temporada (×1.5)')
  })

  it('mostra extras, desconto e serviços com os sinais corretos', () => {
    const linhas = linhasDaSimulacao({
      ...base,
      extras: 90,
      desconto: 60,
      valor_servicos: 40,
    })

    expect(linhas.find((l) => l.label === 'Extras').valor).toBe('+R$ 90.00')
    expect(linhas.find((l) => l.label === 'Desconto').valor).toBe('-R$ 60.00')
    expect(linhas.find((l) => l.label === 'Serviços').valor).toBe('+R$ 40.00')
  })
})